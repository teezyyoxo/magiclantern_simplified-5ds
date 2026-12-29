# SPDX-License-Identifier: GPL-2.0-or-later
"""V51. Identify the task suspended by the registered startup diagnostic."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R2, UC_ARM_REG_R4, UC_ARM_REG_SP

from test_receiver_reply import GATE, TX_TABLE
from test_services import Replay, STACK
from test_startup_assert import LOG, PM_TASK, STAGE
from test_startup_deadline import (CURRENT, HANDLE, OWNER, POSTER, SEQ, SWITCH, Deadline, Diagnostic,
                                   FLAGS, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_registration import PM_ENTRY, Registration, words
from test_startup_heap import FREE
from test_startup_defaults import Defaults, PNG, neutral, snapshot

PACKET, ACTION, RECORD, TOKEN, INDEX, BUFFER, SIGNAL = (0x350000+256*i for i in range(7))
ERROR_KEY, ACTION_KEY = 0x80030002, 0x80030001
HANDLER = [(0x1da4, 0x1da8), (0xfe54d084, 0xfe54d092), (0xfe0eef6a, 0xfe0ef03a),
           (0xfe465ce2, 0xfe465d3e), (0xfe3f4164, 0xfe3f4168), (0x1876, 0x1886),
           (0xfe3f4200, 0xfe3f4204), (0x20ec, 0x2138), (0x1c78, 0x1c7c),
           (0xfe3f4430, 0xfe3f4434), (0x2164, 0x2180), (0x1c80, 0x1c84),
           (0x80000f50, 0x80000f64), (0x80000d58, 0x80000da6),
           (0x8000099c, 0x800009ec), (0x8000085e, 0x80000876)]


class Report(Deadline):
    enabled = True

    def step(self, cpu, pc, size, data):
        if pc == STAGE and self.load(CURRENT) == POSTER and self.load(0x4548):
            # Keep the worker post separate from the six sequencer sends.
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def initial_messages(self):
        super().initial_messages()
        cpu = self.cpu
        cpu.mem_map(PACKET, 4096)
        saved = cpu.context_save()
        self.copy(0x5c78, 0xfeeaa720+0x5c78-0x4000, 4)
        v.require(not self.load(0x5c78) and not self.load(0x4548), "initial diagnostic state")
        with self.allow((0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa)):
            cpu.emu_start(0xfe0efa07, 0xfe0efa0c, count=20)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0efa0c and self.load(0x5c78) == 0xfe0eef6b,
                  "registered handler")
        # Add the action owner from the group-three registration fragment.
        self.store(0xa348, INDEX)
        self.pending = deque([(0xfe3f4510, (36,), RECORD), (0xfe3f4528, (RECORD+4, 0xfe9fc190, 4), self.copy),
                              (0xfe3f4510, (24,), TOKEN)])
        cpu.reg_write(UC_ARM_REG_R4, 0xa33c)
        cpu.reg_write(UC_ARM_REG_SP, STACK-32)
        with self.allow((0xfe2df2de, 0xfe2df302), (0xfe350a5a, 0xfe350b1c)):
            cpu.emu_start(0xfe2df2df, 0xfe2df302, count=5000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe2df302 and not self.pending
                  and self.load(INDEX+0x90) == self.load(RECORD+24) == TOKEN
                  and self.load(TOKEN+12) == 0xfe2de0fd and self.load(RECORD) == ACTION_KEY,
                  "action registration")
        cpu.context_restore(saved)

    def run_to(self, start, end):
        if end != 0xfe0f0988:
            return super().run_to(start, end)
        Registration.run_to(self, start, end)
        cpu = self.cpu
        saved, tail = cpu.context_save(), self.pending
        v.require(not tail and self.load(HANDLE) == self.handle and self.load(CURRENT) == OWNER
                  and self.load(OWNER+72) & 255 == 254 and not self.load(0x468c)
                  and len(self.capture) == 1, "after deletion")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        row = self.set_ready(POSTER, 17)
        self.store(CURRENT, POSTER)
        self.store(CURRENT+12, row)
        self.pending = deque()
        before_poll = self.code[:]
        try:
            self.produce()
        except Diagnostic:
            self.code = before_poll
            self.polling = False
            self.report()
        else:
            raise AssertionError("missing diagnostic")
        v.require(not self.pending and not self.load(row) and self.load(CURRENT) == OWNER
                  and self.load(CURRENT+12) == self.row and self.load(self.row) == OWNER
                  and cpu.mem_read(POSTER+73, 1) == bytes([2]) and self.load(0x4548) == 1
                  and self.load(SEQ+32) == 0x106080 and self.sent == [0, 1], "suspension target")
        cpu.context_restore(saved)
        self.pending = tail

    def call(self, name, args, expected, *calls, **opts):
        if name == PM_ENTRY and self.early and len(self.entries) == 5:
            # Deliver the two captured posts separately, after the first
            # sequencer registration and before the file client.
            original = self.code
            self.code = [(a, b) for a, b in original if not (a <= 0xfe3f4510 < b or a <= FREE < b)]
            try:
                self.deliver_report()
            finally:
                self.code = original
        super().call(name, args, expected, *calls, **opts)

    def deliver_report(self):
        pm = self.manager_addr
        log = (LOG, (0x8b, 22), 0)
        self.copy(GATE, 0xfeeaa720+GATE-0x4000, 4)
        v.require(self.load(GATE) == 1 and not self.load(GATE-4) and not self.load(0x4530), "gate")
        # Use one empty transmit slot and a RAM signal word. No peer.
        self.store(0xa29c, 0)
        self.store(TX_TABLE, BUFFER)
        self.store(0xa2bc, SIGNAL)
        if not self.enabled:
            self.store(GATE, 0)
        with self.allow((0xfe350274, 0xfe3503d2), (0xfe0efd20, 0xfe0efdac),
                        (0xfe0ef69e, 0xfe0ef6a0), (0xfe0ef286, 0xfe0ef288),
                        (0xfe465ce2, 0xfe465d3e), (0xfe2de0fc, 0xfe2de126), (0xfe54b73c, 0xfe54b78c),
                        (0xfe323c46, 0xfe323cae), (0xfe3f3daa, 0xfe3f3db4)):
            Defaults.call(self, PM_ENTRY, (pm, 6, PACKET, 16), self.machine_addr, log,
                          (LOG, (0x8b, 22, 0xfe0f0134, 0x65, 0xfe0f0120), 0),
                          (0xfe3f4510, (14,), ACTION), (0xfe3f4528, (ACTION+12, None, 2), self.copy),
                          (STAGE, (PM_TASK, pm, 6, ACTION, 14), 0), (FREE, (PACKET,), 0))
            v.require(self.cpu.mem_read(ACTION, 14) == words(1, ACTION_KEY, 2)+bytes((0x65, 1))
                      and self.load(0x4530) == 29, "action translation")
            steps = [(0xfe3f4528, (None, None, 3), self.copy)]
            if self.enabled:
                steps.append((0xfe3f4528, (BUFFER+5, None, 6), self.copy))
            Defaults.call(self, PM_ENTRY, (pm, 6, ACTION, 14), self.machine_addr,
                          *steps, (FREE, (ACTION,), 0))
        v.require(self.cpu.mem_read(BUFFER+2, 10) == (bytes((1, 8, 8, 6, 3, 3, 0x65, 1, 0, 0))
                  if self.enabled else bytes(10)), "abort frame")
        v.require(self.load(0xa29c) == self.enabled and self.load(SIGNAL) == 0xc0003*self.enabled,
                  "serial queue")

    def report(self):
        cpu = self.cpu
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x1da4 and cpu.reg_read(UC_ARM_REG_R2) == 0x165,
                  "diagnostic entry")
        # Isolate the worker as task one for the kernel lookup. The manager
        # and file task pool returns at the context switch boundary.
        pool, count = self.load(0x467c), self.load(0x46b0)
        self.store(0x467c, POSTER)
        self.store(0x46b0, 1)
        self.store(POSTER+64, 1)

        def name(task, dest):
            self.store(dest, self.load(0xfe741e48))
            return 0

        # Name, timestamp, diagnostic output and post acceptance are
        # service boundaries. The diagnostic output service never runs.
        self.pending = deque([(0xfe3f4438, (2, None), name), (0xfe465788, (), 0),
                              *[(LOG, (0x8b, 6), 0)]*3, (0xfe3f4510, (16,), PACKET),
                              (0xfe3f4528, (PACKET+12, None, 4), self.copy),
                              (STAGE, (PM_TASK, self.manager_addr, 6, PACKET, 16), 0),
                              (0xfe52ba7a, (None,), 0), (0xfe595676, (None, None), 0),
                              (LOG, (0x8b, 6), 0), (0xfe3f4130, (12, 0xfdfa0000, 2, 0x20000), 0)])
        original = self.code
        self.code = [(a, b) for a, b in original if not any(a <= pc < b for pc, _, _ in self.pending)]
        try:
            with self.allow(*HANDLER):
                Registration.run_to(self, 0x1da4, SWITCH)
        finally:
            self.code = original
        self.store(0x467c, pool)
        self.store(0x46b0, count)
        v.require(cpu.mem_read(PACKET, 16) == words(1, ERROR_KEY, 4, 29), "diagnostic property")


def check_frames(dest):
    names = {f"v51-{heap}-{gate}-{result}.png" for heap in ("nested", "fallback")
             for gate in ("queued", "disabled") for result in ("ready", "limit")}
    v.require({p.name for p in dest.iterdir()} == names, "V51 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = 0
    for gate, sample in product(("queued", "disabled"), (20001, 0)):
        class Probe(Report):
            enabled, ready_on = gate == "queued", sample

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            v.require(r.load(0x4530) == 29 and r.load(0x4548) == 1
                      and r.cpu.mem_read(POSTER+73, 1) == bytes([2]), "worker resumed")
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                result = "ready" if sample else "limit"
                snapshot(r, pixels, dest, f"{heap}-{gate}-{result}", "v51")
        print("PASS:", gate, "16 starts, samples", r.reads)
    v.require(menus == 64, "diagnostic coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus with the device worker suspended")
    print("LIMIT: supplied post acceptance, context restores and service returns. No peer or diagnostic output.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
