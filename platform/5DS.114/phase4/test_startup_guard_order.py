# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Follow the timed startup waiter into FileMgr and the second guard check."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_natural import CODE, DEVICE, DRIVE, FLAG, INIT, REGISTER, ROUTE, SLOT, TYPES, Presence
from test_startup_pipeline import (CASES, CLEANUP, CURRENT, EVENT, HEAD, OWNER, Measured,
                                   Pipeline, bundle, stock, v, verify_v33)
from test_startup_registration import Dispatch, WAIT


class AtGuard(Exception):
    """Observe the branch before the next device service."""


class Timed(Pipeline):
    in_constructor = tail_started = False

    def parked_state(self):
        head = self.load(HEAD)
        v.require(head, "pending timer")
        due = self.load(head+12)*1000 + self.load(head+16)//1000000
        return self.load(FLAG), self.load(EVENT+8), head, due

    def run_stage(self, start):
        if self.received != [0]:
            return super().run_stage(start)
        self.observations = []
        table = bytes(self.cpu.mem_read(0x5d50, 12))
        count = self.load(0x46bc)
        with self.allow(*WAIT):
            self.run_to(start, 0xfe0f0968)
            tail, self.pending = self.pending, deque()
            try:
                self.blocked()
            except Measured:
                v.require(self.cpu.reg_read(UC_ARM_REG_PC) == CLEANUP and not self.pending
                          and self.load(CURRENT) == OWNER, "cleanup after transfer")
            else:
                raise AssertionError("missing pipeline observation")
            self.pending = tail
            self.parked = self.parked_state()
            deadlines = self.parked[-1], self.next_irq, self.signal_at
            self.next_time = min(t for t in deadlines if t is not None)
        # Return queue lookup to the outer startup fixture. From here the
        # transfer contexts stay parked. Preserve the flag, event, deadlines
        # and worker state. Charge no time to the FileMgr work in this window.
        self.cpu.mem_write(0x5d50, table)
        self.store(0x46bc, count)
        self.tail_started = True
        Dispatch.run_stage(self, CLEANUP | 1)

    def step(self, cpu, pc, size, data):
        if self.running_dma or self.tail_started:
            if pc in (INIT, 0xfe3e07a0, 0xfe0ee85c, REGISTER, 0xfe2f2062, 0xfe3e03f2, 0xfe3e032a):
                self.observations.append((pc, self.now, self.load(FLAG)))
        if self.tail_started and pc == REGISTER:
            v.require(self.pending.popleft() == (REGISTER, (0x24, 28, DRIVE), 0), "V47 entry")
            v.require(tuple(cpu.reg_read(r) for r in REGS[:3]) == (0x24, 28, DRIVE), "drive args")
            self.in_constructor = True
            # Move the supplied V47 drive allocations one page past the
            # live DMA queues. Leave the worker state and guard intact.
            cpu.mem_map(SLOT+4096, 4096)
            self.pending = deque()
            for entry, args, result in Presence.setup(self):
                if entry == INIT:
                    break
                if isinstance(result, int) and SLOT <= result < SLOT+4096:
                    result += 4096
                args = tuple(n+4096 if isinstance(n, int) and SLOT <= n < SLOT+4096 else n
                             for n in args)
                self.pending.append((entry, args, result))
            self.code = [*ROUTE, *TYPES, *CODE]
        if self.in_constructor:
            if pc in (0xfe3e03f2, 0xfe3e032a):
                v.require(not self.pending and self.load(DEVICE+4096+0x7c) == 3, "first device")
                self.later_state = self.parked_state()
                self.outcome = (pc, self.load(FLAG), self.load(EVENT+8))
                raise AtGuard
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def check_order(self):
        finished = int(self.take is not None)
        branch = 0xfe3e03f2 if finished else 0xfe3e032a
        event = 32 if finished else (0 if self.profile_name == "final" else 4)
        expected = [(INIT, 0, 0), (0xfe3e032a, 0, 0)]
        if finished:
            expected.extend([(0xfe3e07a0, self.now, 0), (0xfe0ee85c, self.now, 1)])
        expected.extend((pc, self.now, finished) for pc in (REGISTER, 0xfe2f2062, INIT, branch))
        v.require(self.observations == expected and self.outcome == (branch, finished, event)
                  and self.parked == self.later_state, "guard branch")
        if not finished:
            deadline = {"fifth": 1006, "final": 1003, "transfer": 1008}[self.profile_name]
            v.require(self.wait == 9 and self.now == 1000 and self.next_time == deadline,
                      "outstanding input")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = skipped = 0
    for label in CASES:
        class Probe(Timed):
            profile_name = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except AtGuard:
                r.check_order()
                runs += 1
                skipped += r.outcome[1]
            else:
                raise AssertionError("missing second initializer")
        print("PASS:", label, "2 starts, guard at", r.now, "skipped", r.outcome[1],
              "event", r.outcome[2], "next input", r.next_time)
    v.require((runs, skipped) == (16, 10), "guard coverage")
    print("PASS: 16 timed starts, 10 skips, 6 entries before the first sample post")
    print("LIMIT: separate queue fixtures, no elapsed FileMgr time. Stop at the second guard.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
