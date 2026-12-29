# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Distinguish the live DMA event from an explicit old-handle control."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_file_resume import (BASE, CASES, COUNT, CURRENT, EVENT, FILE_THREAD, FQUEUE,
                                      HEAD, IDLE, REGS, STOP, SWITCH, TIMER, TWO, Resume,
                                      bundle, run_pair, stock, v, verify_v33)
from test_startup_workers import ONE

SET, POLL, CLEAR = 0xfe3f44a8, 0xfe3f42a0, 0xfe3f43c8
WAKE, WAIT = 0xfe3df83c, 0xfe3df838


class Events(Resume):
    posting = False

    def step(self, cpu, pc, size, data):
        if self.posting and pc in (POLL, CLEAR, WAIT, WAKE):
            task = self.load(CURRENT)
            arg = cpu.reg_read(REGS[0])
            if pc == WAKE:
                v.require(arg == 0, "event wait result")
                self.wakes.append(task)
            else:
                v.require(arg == self.live, "worker read stale handle")
                bits = cpu.reg_read(REGS[1])
                if pc == CLEAR:
                    self.cleared.append((task, bits))
                elif pc == POLL:
                    self.polls.append((task, bits))
                else:
                    self.waits.append((task, bits, cpu.reg_read(REGS[2])))
        super().step(cpu, pc, size, data)

    def post(self, handle, expected):
        cpu = self.cpu
        self.wakes, self.polls, self.cleared, self.waits = [], [], [], []
        # Supply just an event post in interrupt context at idle. Let the
        # kernel choose the tasks and run the worker loop until it sleeps.
        self.store(CURRENT+4, 1)
        v.require(self.inject(SET, handle, 16) == STOP and not cpu.reg_read(REGS[0]), "event post")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        for task in expected:
            v.require(self.load(CURRENT) == task and self.execute_slice(self.start_task(task)) == SWITCH,
                      "wake selection")
            self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        v.require(self.load(CURRENT) == IDLE and not self.load(HEAD) and self.load(FQUEUE) == FILE_THREAD
                  and self.wakes == expected and self.waits == [(task, 63, 0) for task in expected],
                  "worker sleep order")
        v.require(self.polls == [(task, bit) for task in expected for bit in (8, 16, 32, 4, 1, 4, 2)]
                  and self.cleared == ([(TWO, 16)] if handle == self.live else []),
                  "worker event consumption")
        v.require((self.load(COUNT), self.load(TIMER), len(self.calls)) == self.before
                  and not self.load(EVENT+32), "extra activity")

    def check_result(self):
        super().check_result()
        self.live = self.load(BASE+24)
        self.before = self.load(COUNT), self.load(TIMER), len(self.calls)
        self.posting = True
        self.post(self.live, [TWO])
        v.require(self.load(EVENT) == ONE and not self.load(EVENT+8)
                  and self.load(EVENT+24) == self.load(EVENT+28) == TWO, "live event only")
        # No source for this old handle is presumed. Test a counterfactual
        # after the unchanged startup and current-handle observations.
        self.post(self.old_event, [ONE])
        self.joined()
        self.post(self.live, [TWO, ONE])
        self.joined()

    def joined(self):
        v.require(not self.load(EVENT) and not self.load(EVENT+4) and self.load(EVENT+8) == 16
                  and self.load(EVENT+24) == TWO and self.load(EVENT+28) == ONE
                  and self.load(TWO+4) == ONE and self.load(ONE) == TWO, "replacement wait list")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Events, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, last wake order", r.wakes, "clears", r.cleared)
    v.require(runs == 4, "event coverage")
    print("PASS: 4 starts, 12 controlled posts, 16 worker wakes and 8 clears")
    print("LIMIT: explicit posts after idle. No natural source established for the old handle.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
