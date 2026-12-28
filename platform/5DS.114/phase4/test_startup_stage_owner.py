# SPDX-License-Identifier: GPL-2.0-or-later
"""V43. Follow the second stage-one dispatch from the V35 queue."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

from test_services import STOP
from test_startup_heap import HEAP
from test_startup_overlap import (FLAGS, HANDLE, LOCK, LOCK_STEPS, LOG, Measured, Overlap,
                                  POST, Q, READ, RECV, RELEASED, RETURNED, SEQ, bundle,
                                  stock, v, verify_v33)
from test_startup_services import COMPLETE, FM, FM_TASK

REGISTRATIONS = (0xfe5ac2e8, 0xfe5ac352, 0xfe5ac3bc)
SENDERS = (0xfe413843, 0xfe4138ad, 0xfe413905)
MISS = [(LOG, (0, 2), 0), (LOG, (0, 22), 0)]


class StageOwner(Overlap):
    checking = repeating = False

    def register(self, index, count):
        if self.repeating and index in (1, 3):
            return []
        return super().register(index, count)

    def file_setup(self):
        steps = super().file_setup()
        if self.repeating:
            # Existing manager and shutdown subscriber skip construction.
            begin = next(i for i, s in enumerate(steps) if s[0] == 0xfe464784)
            end = next(i for i, s in enumerate(steps) if s[0] == 0xfe3f4970)
            del steps[begin:end]
            steps.remove((0xfe54bb60, (0xfe0f2a09, 0), 0))
            i = steps.index(LOCK_STEPS[1])
            steps[i:i] = MISS
            i = steps.index((LOG, (0, 3), 0))
            steps[i:i+3] = MISS[1:]
        else:
            self.code.append((REGISTRATIONS[0], 0xfe5ac426))
        i = next(i for i, s in enumerate(steps) if s[0] == REGISTRATIONS[0])
        sender = [(LOG, (0x24, 1), 0), (0xfe3f44e0, (0x156, 0), 0)]
        if self.repeating:
            sender.append((LOG, (0x24, 6), 0))
        steps[i:i+3] = [*sender, (0xfe3f4480, (0x156,), 0)]*3
        return steps

    def step(self, cpu, pc, size, data):
        if self.checking and pc == POST:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == HANDLE
                      and cpu.reg_read(UC_ARM_REG_R1) == 2 and not self.load(SEQ+32),
                      "unexpected stage post")
            self.submitted.append(2)
            return
        if self.checking and pc == 0xfe0fd066:
            v.require(not cpu.reg_read(UC_ARM_REG_R0), "stage post failed")
            return
        if not self.checking and (self.consuming or self.repeating):
            if pc == 0xfe0f08dc:
                self.entries.append((self.load(SEQ+28), self.load(SEQ+32)))
            if pc == 0xfe0fcff6:
                self.inline.append(cpu.reg_read(UC_ARM_REG_R1))
            if pc in (0xfe5a7f22, 0xfe5a7f26, 0xfe5ac336, 0xfe5ac3a0, 0xfe5ac40a):
                self.writes.append(pc)
            if pc in REGISTRATIONS:
                i = REGISTRATIONS.index(pc)
                v.require(cpu.reg_read(UC_ARM_REG_R0) == SENDERS[i]
                          and self.load(FM+0x98+4*i) == (SENDERS[i] if self.repeating else 0),
                          "sender registration")
        super().step(cpu, pc, size, data)

    def check_owners(self):
        v.require(self.load(0x50b0) == FM and self.load(FM+4) == FM_TASK
                  and self.load(FM+60) == COMPLETE and self.load(FM+64) == 0x80
                  and tuple(self.load(FM+0x98+4*i) for i in range(3)) == SENDERS
                  and self.load(0x4934) == self.load(0x4544) == 1, "file ownership")
        v.require(self.writes == [0xfe5a7f22, 0xfe5a7f26, 0xfe5ac336, 0xfe5ac3a0, 0xfe5ac40a],
                  "callback initialization sites")
        self.check_subscription()
        expected = [11, 37, 4, 6] + ([11, 4] if self.repeating else [])
        v.require([self.load(p+12) for p in self.packets] == expected
                  and len(set(self.packets)) == len(expected), "registration packets")
        if self.repeating:
            for old, new in ((0, 4), (2, 5)):
                length = 16+4*expected[old]
                v.require(self.cpu.mem_read(self.packets[old], length)
                          == self.cpu.mem_read(self.packets[new], length), "repeated registration")

    def check_completions(self):
        # Supply the three outstanding stage-one arguments at the callback
        # boundary. File and property workers do not run in this fixture.
        self.checking = True
        self.submitted = []
        for bit, remaining in zip(self.order, (0x102000, 0x100000, 0)):
            if self.repeating:
                self.call(COMPLETE, (bit,), 3, *MISS)
                remaining = 0xc00
            else:
                self.call(COMPLETE, (bit,), 0, (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK_STEPS)
            v.require(self.load(SEQ+32) == remaining and self.submitted == ([] if remaining else [2])
                      and self.load(Q+16) == (10 if remaining else 0x1000a), "completion routing")

    def run_notifier(self):
        self.entries, self.writes, self.inline = [], [], []
        try:
            super().run_notifier()
        except Measured:
            self.check_owners()
            if self.interleave == LOCK:
                # Resume at the BLX observed by V35 with the same stack and
                # registers. Only the expected service calls change.
                self.consuming = False
                self.repeating = True
                self.pending = deque(self.file_setup())
                self.stop_at = RECV
                with self.allow(*HEAP):
                    self.cpu.emu_start(0xfe0fceed, STOP, count=5000)
                self.stop_at = None
                v.require(self.cpu.reg_read(UC_ARM_REG_PC) == RECV and not self.pending,
                          "stage-one return")
                self.check_owners()
            entries, inline = [(2, 0x106080)], [0x4000]
            if self.repeating:
                entries.append((3, 0xc00))
                inline.extend([0x100000, 0x4000])
            v.require(self.entries == entries and self.inline == inline
                      and self.load(SEQ+32) == (0xc00 if self.repeating else 0x102080)
                      and self.load(Q+16) == 10, "stage masks before external completions")
            self.check_completions()
            raise


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    singles = doubles = 0
    for point in (READ, LOCK, RELEASED, RETURNED):
        class Probe(StageOwner):
            interleave = point

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.checking and r.repeating == (point == LOCK), "incomplete replay")
                singles += not r.repeating
                doubles += r.repeating
            else:
                raise AssertionError("missing stage-one observation")
        print("PASS:", hex(point), "16 starts", "duplicate" if point == LOCK else "single")
    v.require((singles, doubles) == (48, 16), "stage coverage")
    print("PASS: 48 single dispatches posted stage two, 16 repeated dispatches retained 0xc00")
    print("PASS: 80 stage-one entries, 64 file managers, 288 registration submissions")
    print("LIMIT: forced overlap, supplied completion calls and modeled file and property tasks.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
