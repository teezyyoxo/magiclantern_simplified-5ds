# SPDX-License-Identifier: GPL-2.0-or-later
"""V62. Follow the power observer's request into the outbound serial ring."""
from collections import deque
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_receiver_reply import GATE, TX_TABLE
from test_services import REGS, Replay, STACK, STOP
from test_startup_delivery import (ALLOC, FIRST, FLAGS, FREE, KEYS, LOG, MANAGER, PM_TASK, PNG,
                                   PROFILES, REG, SEND, Delivery, bundle, expected_pixels,
                                   neutral, snapshot, stock, v, verify_v33, words)
from test_startup_overlap import MASK

KEY, SET, COPY = 0x80020001, 0xfe465ce2, 0xfe3f4528
INDEX, RECORD, OWNER, CHANGE, BUFFER, SIGNAL = (FIRST+i*256 for i in range(1, 7))
WORK = [(0xfe350274, 0xfe3503d2), (0xfe34fad8, 0xfe34fb02), (SET, 0xfe465d3e),
        (0xfe54b73c, 0xfe54b78c), (0xfe323c46, 0xfe323cae), (0xfe3f3daa, 0xfe3f3db4),
        (0xfe2df954, 0xfe2df99c), *MASK]


class PowerChange(Delivery):
    installing = False
    queued = False

    def install(self):
        # Execute the first two rows of the group-four installer only.
        cpu = self.cpu
        self.pending = deque([(0xfe464784, (1, 132), INDEX)])
        for i in range(2):
            rec = RECORD+36*i
            self.pending.extend([(ALLOC, (36,), rec), (COPY, (rec+4, 0xfe9fc430+16*i, 4), self.copy),
                                 (ALLOC, (24,), OWNER+24*i)])
        saved = cpu.context_save()
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.installing = True
        cpu.emu_start(0xfe2df955, STOP, count=8000)
        self.installing = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe2df996 and not self.pending
                  and self.load(0xa34c) == INDEX and self.load(INDEX+4) == OWNER+24
                  and self.load(RECORD+36) == KEY and self.load(RECORD+60) == OWNER+24
                  and self.load(OWNER+36) == 0xfe2ddb95 and self.load(OWNER+40) == 0xfe9fc434,
                  "request owner")
        cpu.context_restore(saved)

    def configure_ring(self, mode):
        self.mode = mode
        self.slot = 49 if mode == "wrap" else 0
        self.copy(GATE, 0xfeeaa720+GATE-0x4000, 4)
        v.require(self.load(GATE) == 1, "initial gate")
        self.store(GATE-4, int(mode == "inhibit"))
        if mode == "closed":
            self.store(GATE, 0)
        self.store(0xa29c, self.slot)
        self.store(TX_TABLE+4*self.slot, BUFFER)
        self.store(0xa2bc, SIGNAL)
        self.store(SIGNAL, 0)
        self.cpu.mem_write(BUFFER, bytes(16))
        self.cpu.mem_write(CHANGE, bytes([0xff])*16)
        self.owners, self.frames = [], []

    def step(self, cpu, pc, size, data):
        if self.installing and pc == 0xfe2df996 and self.load(INDEX+4):
            cpu.emu_stop()
            return
        if self.delivering:
            if pc == SET:
                v.require(self.pending.popleft() == (SET, (KEY, None, 4), 0)
                          and cpu.reg_read(REGS[2]) == 4, "power setter")
                self.pending.extendleft(reversed([
                    (ALLOC, (16,), CHANGE), (COPY, (CHANGE+12, None, 4), self.copy),
                    (SEND, (PM_TASK, self.manager_addr, 6, CHANGE, 16), 0)]))
            if pc == SEND and cpu.reg_read(REGS[2]) == 6:
                v.require(not self.queued and cpu.mem_read(CHANGE, 16) == words(1, KEY, 4, 0),
                          "change packet")
                self.queued = True
                return Replay.step(self, cpu, pc, size, data)
            if pc == 0xfe2ddb94:
                self.owners.append(tuple(cpu.reg_read(r) for r in REGS[:2]))
            if pc == 0xfe54b73c:
                self.frames.append(tuple(cpu.reg_read(r) for r in REGS[:3]))
                v.require(cpu.mem_read(cpu.reg_read(REGS[3]), 2) == bytes(2), "owner data")
        super().step(cpu, pc, size, data)

    def change_steps(self):
        steps = []
        if self.mode == "absent":
            steps.append((LOG, (None, 3, None, KEY, 0xb08), 0))
        elif self.mode != "inhibit":
            steps.append((COPY, (None, None, 2), self.copy))
            if self.mode != "closed":
                steps.append((COPY, (BUFFER+5, None, 5), self.copy))
        return [*steps, (FREE, (CHANGE,), 0)]

    def check_ring(self):
        present = self.mode != "absent"
        sent = self.mode in ("open", "wrap")
        v.require(self.owners == [(0xfe9fc434, CHANGE+12)]*present
                  and self.frames == [(4, 1, 2)]*present, "owner dispatch")
        frame = bytes((1, 6, 6, 5, 4, 1, 0, 0, 0))
        v.require(self.cpu.mem_read(BUFFER+2, 9) == (frame if sent else bytes(9))
                  and self.load(0xa29c) == (self.slot+sent) % 50
                  and self.load(SIGNAL) == 0xc0003*sent, "transmit slot")

    def call(self, name, args, expected, *steps, **opts):
        # As in V61, supply acceptance. Dispatch the change ahead of
        # the acknowledgments in the order observed at the send boundary.
        if self.queued and name == MANAGER and args[1] == 5:
            pm = self.manager_addr
            head = self.load(self.nodes[KEYS[0]][0][0]+4)
            before = self.load(head-16)
            v.require(before == 2+self.copies and self.load(pm+28) == KEYS[0], "active drive key")
            self.queued = False
            super().call(MANAGER, (pm, 6, CHANGE, 16), self.machine_addr,
                         *self.change_steps(), limit=10000)
            self.check_ring()
            v.require(self.load(pm+28) == KEYS[0] and self.load(head-16) == before,
                      "early retirement")
        super().call(name, args, expected, *steps, **opts)

    def exercise(self):
        self.prepare_delivery()
        self.copies = 1
        self.subscribe(FIRST)
        self.delivering = True
        self.notify_drive(0, 1, 1)
        self.notify_drive(0, 1, 1)
        v.require(not self.power_requests, "initial or unchanged value")
        for i, mode in enumerate(("absent", "open", "closed", "inhibit", "wrap")):
            if mode == "open":
                with self.allow(*WORK):
                    self.install()
            if mode == "closed":
                self.delivering = False
                self.call(REG | 1, self.builder, 0x80000000, *self.packet_steps(FIRST+32))
                self.subscribe(FIRST+32)
                self.copies = 2
                self.delivering = True
            self.configure_ring(mode)
            with self.allow(*WORK):
                self.notify_drive(0, 2-i % 2, 1)
            v.require(not self.queued and self.power_requests == [(KEY, 0)]*(i+1), "change count")
        self.delivering = False


def check_frames(dest):
    names = {f"v62-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V62 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for label in PROFILES:
        class Probe(PowerChange):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.exercise()
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v62")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 448 shared notifications, 320 changes, 128 populated transmit slots")
    print("LIMIT: ordered delivery, supplied allocation, queue acceptance and RAM transmit slots.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
