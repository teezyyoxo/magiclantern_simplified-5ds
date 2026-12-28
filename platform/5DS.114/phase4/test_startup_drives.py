# SPDX-License-Identifier: GPL-2.0-or-later
"""V46. Follow drive registration, the drive task and the FileMgr callback."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_defaults import (DRIVE, FLAGS, FM, FM_TASK, MATCH, SET, GIVE, LOG, LOG3, PNG, SEQ, STAGE, TAKE,
                                   VALUE, Defaults, Measured, bundle, expected_pixels, neutral,
                                   snapshot, stock, v, verify_v33)
from test_startup_queue import RECV, RW

ROOT, SLOT, DEVICE, NODE = 0xe874, 0x350000, 0x350100, 0x350300
QUEUE, LOCK, SEND, ALLOC = 0x180, 0x182, 0xfe3f4390, 0xfe3f4510
BRIDGE, EASY, EVENT = 0xfe5164a1, 0xfe516b81, 0x186
LOG1 = (LOG, (0x1e, 1), 0)
LOCKED = (0xfe3f44e0, (LOCK, 0), 0)
ROUTE = [(0xfe12887a, 0xfe12888c), (0xfe516b80, 0xfe516c48),
         (0xfe46e86a, 0xfe46e8a4), (0xfe46e8d8, 0xfe46e94a), (0xfe46dac4, 0xfe46dac8),
         (0xfe46e204, 0xfe46e206), (0xfe5166a0, 0xfe5166c8), (0xfe516776, 0xfe516798),
         (0xfe5167b2, 0xfe5167be), (0xfe28e8f0, 0xfe28ec0c), (0xfe28f078, 0xfe28f0fa),
         (0xfe28f126, 0xfe28f184), (0xfe5164a0, 0xfe516606), (0xfe2f36e8, 0xfe2f3872)]


class AlternateDone(Exception):
    """The alternate caller has consumed its event."""


class Drives(Defaults):
    scenario = "mounted"
    routing = False

    def initial_messages(self):
        self.mode = {"error": "waiting", "held": "waiting", "presence": "normal"}.get(self.scenario, "released")
        super().initial_messages()
        self.cpu.mem_map(SLOT, 4096, RW)
        self.mail, self.drive_events, self.bridge = deque(), [], []

    def step(self, cpu, pc, size, data):
        if self.routing:
            if pc == RECV:
                q, dst, timeout = (cpu.reg_read(r) for r in REGS[:3])
                v.require(q == QUEUE and not timeout and self.mail and
                          self.mail.popleft() == (self.load(ROOT+32), SLOT), "drive receive")
                self.store(dst, ROOT+32)
                cpu.reg_write(UC_ARM_REG_R0, 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc in (DRIVE-1, EASY-1):
                v.require(pc+1 == self.load(0xa9ec), "listener")
                self.drive_events.append(tuple(cpu.reg_read(r) for r in REGS))
            if pc == BRIDGE-1:
                self.bridge.append(tuple(cpu.reg_read(r) for r in REGS))
            if pc == 0xfe28ea40:
                cpu.emu_stop()
                return
        super().step(cpu, pc, size, data)

    def drive_send(self, queue, packet, wait):
        v.require(not self.mail and self.load(packet+4) == SLOT and queue == QUEUE
                  and packet == ROOT+32 and not wait, "drive post")
        self.mail.append((self.load(packet), SLOT))
        return 0

    def setup(self):
        priority = 30 if self.scenario == "easy" else 28
        steps = [(0xfe1e30b4, (), 0), (0xfe465566, (None, 0, 0xfe51669d), 0),
                 (0xfe465566, (None, 0, 0xfe516699), 0), LOG1, (0xfe3f4460, (None, 100), QUEUE),
                 (0xfe3f44d0, (None, 1), LOCK), (0xfe2e3444, (), 0),
                 (ALLOC, (16,), SLOT), LOG1, (ALLOC, (16,), SLOT+16), LOG1,
                 (0xfe3f4478, (None, priority, 0x1000, 0xfe28e9b7, 0), 0x184)]
        # Model type 1 for the tested first slot and type 3 for the unused
        # second slot. Neither device constructor accesses physical media.
        for index, kind, init in ((0, 1, 0xfe2f32d0), (1, 3, 0xfe2f2062)):
            device = DEVICE+192*index
            steps.extend([(0xfe2e3504, (index,), kind), (ALLOC, (192,), device),
                          (0xfe3f4518, (device, 192), self.zero), (init, (device,), 0),
                          LOG1, (ALLOC, (20,), NODE+20*index), LOG1])
        return [*steps, LOG1]

    def call(self, name, args, expected, *calls, **opts):
        if name == DRIVE and args[1] == 1:
            # Replace V45's direct pre-registration callback with a supplied
            # presence property consumed in state zero.
            self.store(VALUE+16, 1)
            key = 0x8000001d
            super().call(0xfe5a7d29, (key, FM, VALUE+16, 4), None,
                         (STAGE, (FM_TASK, FM, 1, key, VALUE+16), 0))
            packet = self.file_queue.pop()
            super().call(0xfe5a7dc7, packet, self.file, TAKE, (LOG, (0x24, 2), 0), GIVE)
        elif name == DRIVE and args[1] == 15:
            self.worker(8)
        elif name == 0xfe5a7dc7 and args[1] == 2:
            v.require(calls[1] == (0xfe46e86a, (0x24, 28, DRIVE), 0), "registration")
            steps = [calls[0], *self.setup(), calls[2]]
            tail = calls[3:]
            if self.present:
                v.require(tail[0] == (0xfe46e8d8, (1, 0, 0), 0), "prepare request")
                steps.extend([(LOG, (0x21, 1), 0), LOCKED, LOG1, LOG1, LOG1, (SEND, (QUEUE, ROOT+32, 0), self.drive_send)])
                tail = tail[1:]
            self.routing = True
            with self.allow(*ROUTE):
                super().call(name, args, expected, *steps, *tail, limit=10000)
            self.routing = False
            v.require(self.load(0xa9ec) == DRIVE and self.load(ROOT+8) == BRIDGE
                      and self.load(ROOT) == NODE and self.load(NODE+12) == 0xfe2f36e9
                      and self.load(NODE+32) == 0xfe2f252d and self.load(ROOT+4) == SLOT
                      and list(self.mail) == ([(8, SLOT)] if self.present else []), "drive registration")
        else:
            super().call(name, args, expected, *calls, **opts)

    def worker(self, kind):
        v.require(list(self.mail) == [(kind, SLOT)], "drive command")
        steps = [LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0), LOG1, LOG1, (LOG, (0x23, 3), 0)]
        if kind == 8:
            steps.extend([(0xfe2befd8, (0, DEVICE), 0), (0xfe2e3546, (), 0),
                          (0xfe2f3340, (DEVICE, 0, 0), int(self.scenario != "error"))])
            if self.scenario == "error":
                steps.extend([(LOG, (0x23, 6), 0), LOG3, (0xfe3f5066, (1,), 0),
                              (0xfe5ab17c, (0x82104001,), 0), (STAGE, (FM_TASK, FM, 6, 1, 1), 0)])
            else:
                notify = ([(LOG, (0x21, 3), 0), (0xfe3f3dc0, (EVENT, 1), self.event)]
                          if self.scenario == "easy" else [LOG3, LOG3, (STAGE, (FM_TASK, FM, 6, 0, 1), 0)])
                steps.extend([(0xfe2bf276, (DEVICE, 0), 0), (0xfe48b714, (DEVICE+156, None, 65), 0),
                              (0xfe516c80, (), 0), (0xfe267ebe, (DEVICE, DEVICE+156, 0, 0), 0),
                              (0xfe51640c, (0,), 0), (0xfe2bf1ac, (DEVICE, 0), 0),
                              (0xfe46eb84, (0,), 0), (0xfe46ebaa, (0,), 0), (0xfe46eb9c, (0,), 0),
                              *notify,
                              (0xfe28f686, (0,), 0), (LOG, (0x23, 3), 0)])
        elif self.scenario == "easy":
            steps.extend([(LOG, (0x21, 3), 0), (0xfe2684c8, (), 0), (LOG, (0x21, 1), 0),
                          LOCKED, LOG1, LOG1, LOG1, (SEND, (QUEUE, ROOT+32, 0), self.drive_send)])
        else:
            steps.append(LOG3)
        self.pending = deque(steps)
        self.routing = True
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
        with self.allow(*ROUTE):
            cpu.emu_start(0xfe28e9b7, STOP, count=5000)
        self.routing = False
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea40
                  and list(self.mail) == ([(8, SLOT)] if kind == 1 and self.scenario == "easy" else []),
                  "drive task did not finish")

    def alternate(self):
        # The other registration uses the same bridge, but a different
        # listener. Run the pointer-argument caller to its event wait.
        cpu = self.cpu
        start = list(self.file_queue)
        self.store(SLOT+0x400, 1)
        self.pending = deque([*self.setup(), (0xfe3f3d2e, (100,), 0),
                              (0xfe3f43d8, (None, 0), EVENT), LOCKED, LOG1, LOG1,
                              (SEND, (QUEUE, ROOT+32, 0), self.drive_send)])
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(UC_ARM_REG_R0, SLOT+0x400)
        with self.allow(*ROUTE):
            cpu.emu_start(0xfe12887b, 0xfe516c26, count=5000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe516c26 and not self.pending
                  and self.load(0xa9ec) == EASY and self.load(ROOT+8) == BRIDGE, "alternate listener")
        waiter = cpu.context_save()
        self.worker(1)
        self.worker(8)
        v.require(self.drive_events == [(0, 1, 1, 0), (0, 15, 1, 0x2000), (0, 8, 1, 0)]
                  and self.bridge == [(0, 5, 0, 1), (0, 1, 0, 8), (0, 2, 0, 8), (0, 5, 0, 8)]
                  and self.bits == 1 and not self.load(FM+0xcc) and list(self.file_queue) == start
                  and not self.completions and self.load(SEQ+32) == 0x102080, "alternate dispatch")

        def read_event(handle, dst):
            self.store(dst, self.bits)
            return 0

        self.pending = deque([(0xfe3f43d0, (EVENT, 3, 0), 0), (0xfe3f4300, (EVENT, None), read_event),
                              (0xfe3f43e0, (EVENT,), 0)])
        cpu.context_restore(waiter)
        with self.allow(*ROUTE):
            cpu.emu_start(0xfe516c27, STOP, count=100)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending
                  and cpu.reg_read(UC_ARM_REG_SP) == STACK and not cpu.reg_read(UC_ARM_REG_R0),
                  "alternate return")
        raise AlternateDone

    def event(self, handle, bits):
        self.bits = bits
        return 0

    def check_file(self):
        if self.scenario == "easy":
            self.alternate()
        super().check_file()
        if self.scenario == "presence":
            with self.allow(*ROUTE):
                self.call(0xfe5167b3, (1,), 0, LOCKED, LOG1, LOG1, (SEND, (QUEUE, ROOT+32, 0), self.drive_send))
            self.worker(1)
            v.require(self.load(FM+0xcc) == 1 and not self.file_queue, "late presence")
        if self.scenario == "error":
            self.worker(8)
            packet = self.file_queue.popleft()
            v.require(packet == (FM, 6, 1, 1) and self.load(FM+0xf0) == 1, "drive error")
            self.in_file = True
            self.call(0xfe5a7dc7, packet, self.file, LOG3, (LOG, (0x24, 5), 0),
                      (0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3,
                      *((SET, (key, None, 4), 0) for key in
                        (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015)),
                      *MATCH, (0xfe3fb3f6, (), 0), limit=5000)
            self.in_file = False
            self.remaining &= ~0x2000
            v.require(self.writes == [(0x80000021, 0), (0x80000020, 2), (0x2010006, 0),
                                      (0x2010000, 0), (0x2010010, 0), (0x2010015, 0)]
                      and self.decisions[-1] == (0xfe31eb32, 1, 0x2000)
                      and self.completions[-1] == (0xfe31eb4f, 0x2000)
                      and self.load(self.file+28) == 2 and self.load(FM+0xd0) == 1, "error completion")
        bridge, events = {
            "mounted": ([(0, 1, 0, 8), (0, 2, 0, 8), (0, 5, 0, 8)], [(0, 15, 1, 0x2000), (0, 8, 1, 0)]),
            "error": ([(0, 1, 0, 8), (1, 5, 0, 8)], [(1, 15, 1, 0)]),
            "presence": ([(0, 5, 0, 1)], [(0, 1, 1, 0)]),
            "held": ([], []),
        }[self.scenario]
        v.require(self.bridge == bridge and self.drive_events == events
                  and list(self.mail) == ([(8, SLOT)] if self.scenario == "held" else [])
                  and self.load(SEQ+32) == 0x100000 | self.remaining, "drive event history")

CASES = {"mounted": 0, "error": 0, "presence": 0, "held": 0x2000}


def check_frames(dest):
    names = {f"v46-{heap}-{name}.png" for heap in ("nested", "fallback")
             for name, pending in CASES.items() if not pending}
    v.require({p.name for p in dest.iterdir()} == names, "V46 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    class Alternate(Drives):
        scenario = "easy"

    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        try:
            Alternate(data, packets, thumb, pool, ten, kind, "last")
        except AlternateDone:
            continue
        raise ValueError("alternate listener did not run")
    print("PASS: 16 alternate calls with event return and no file delivery")
    counts = {0: 0, 0x80: 0, 0x2000: 0, 0x2080: 0}
    for name, when in product(CASES, ("early", "late")):
        class Probe(Drives):
            scenario, timing = name, when

        pending = CASES[name] | (0x80 if when == "late" else 0)
        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(pending and r.load(SEQ+32) == pending, "wrong remaining bits")
            else:
                v.require(not pending, "missing stage-one wait")
                r.finish_start(pixels)
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{name}", "v46")
            counts[pending] += 1
        print("PASS:", name, when, "16 starts, pending", hex(pending))
    if dest:
        check_frames(dest)
    v.require(counts == {0: 48, 0x80: 48, 0x2000: 16, 0x2080: 16}, "drive coverage")
    print("PASS: 144 cases, 16 alternate returns, 48 menus, 48 pending 0x80, 16 pending 0x2000, 16 pending 0x2080")
    print("LIMIT: supplied presence, queue delivery and device results. No physical media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
