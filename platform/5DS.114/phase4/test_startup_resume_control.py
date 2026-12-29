# SPDX-License-Identifier: GPL-2.0-or-later
"""V62. Separate the idle callback from an explicit FileMgr resume control."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_activity import IDLE as IDLE_CODE
from test_startup_queued_report import (CASES, COUNT, CURRENT, EVENT, FILE_THREAD, HANDLER,
                                       HEAD, IDLE, POSTER, REGS, REQUEST_SEM, SECOND, SWITCH,
                                       TIMER, TWO, Queued, Watch, bundle, run_pair, stock, v,
                                       verify_v33)
from test_startup_workers import BASE, CANCEL, STOP

RESUME = 0xfe3f41f8
CONTROL = [(RESUME, RESUME+4), (0x2138, 0x2164), (0x1c90, 0x1c94),
           (0x80000d14, 0x80000d58), (0x800009ec, 0x80000a46)]
RETURN_PATH = (0xfe0ef036, 0xfe3de29c, 0xfe3f44d8, 0xfe3de2a2, 0xfe3de23c)


class Control(Queued):
    explicit = False

    def check_original(self):
        # Retain the watch across the timer and resume.
        pass

    def step(self, cpu, pc, size, data):
        if self.continuing or self.explicit:
            if self.continuing and self.reporting and pc == SWITCH:
                self.suspended = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            if pc == 0x800009ec and cpu.reg_read(REGS[0]) == FILE_THREAD:
                v.require(self.explicit, "unexpected FileMgr reactivation")
                self.returned.append(pc)
            if self.explicit and pc in RETURN_PATH:
                v.require(self.load(CURRENT) == FILE_THREAD, "resumed task")
                self.returned.append(pc)
                if pc == 0xfe3f44d8:
                    v.require(cpu.reg_read(REGS[0]) == self.handle and self.load(REQUEST_SEM+8) == 1,
                              "delete posted semaphore")
                if pc == 0xfe3de2a2:
                    v.require(not cpu.reg_read(REGS[0]) and not self.load(self.result) & 65535,
                              "delete status or late result")
            if self.continuing and pc == 0xfe3f44a8:
                self.signals.append((self.now, cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
        super().step(cpu, pc, size, data)

    def idle_service(self):
        self.code.extend(IDLE_CODE)
        self.now += 4000
        # Deliver the callback requested at zero activity. Defer dispatch
        # until it returns, as for the other supplied interrupt boundaries.
        self.store(CURRENT+4, 1)
        v.require(self.inject(0xfe3ddbe3) == STOP and self.load(EVENT+32) == 8, "timer callback")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        for i in range(2):
            if i:
                self.advance_clock()
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH
                      and self.load(CURRENT) == IDLE, "idle service")
            self.task_contexts[TWO] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
        v.require(self.now == 25158 and self.calls[-1] == (25120, TWO, 0xa000001, self.load(BASE+4))
                  and self.signals == [(25120, self.load(BASE+24), 8)] and self.load(TIMER) == 0xffffffff
                  and self.load(EVENT+24) == TWO and not self.load(EVENT+32)
                  and not self.load(HEAD) and self.next_irq is None, "timer completion")

    def check_result(self):
        self.signals, self.returned = [], []
        super().check_result()
        if self.timer_first:
            self.idle_service()
        cpu = self.cpu
        v.require(all(cpu.mem_read(t+73, 1) == b"\x02" for t in (POSTER, FILE_THREAD))
                  and not self.load(COUNT) and self.load(REQUEST_SEM+8) == 1
                  and self.suspended[1] == 0x80000d9b, "no automatic resume")
        self.continuing = False
        self.explicit = True
        self.code.extend([*HANDLER, *CONTROL])
        self.store(CURRENT+4, 1)
        v.require(self.inject(RESUME, self.load(FILE_THREAD+64)*2) == STOP
                  and not cpu.reg_read(REGS[0]) and cpu.mem_read(FILE_THREAD+73, 1) == b"\0",
                  "explicit resume")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        self.task_contexts[FILE_THREAD] = self.suspended
        v.require(self.load(CURRENT) == FILE_THREAD
                  and self.execute_slice(self.start_task(FILE_THREAD)) == SWITCH
                  and self.returned == [0x800009ec, *RETURN_PATH], "diagnostic continuation")
        v.require(self.load(CURRENT) == TWO and cpu.mem_read(POSTER+73, 1) == b"\x02"
                  and self.load(SECOND+16) == 32+(1 << 16) and self.load(EVENT+32) == 4
                  and len(self.finishes) == 21 and self.finishes[-1] == self.now
                  and self.load(COUNT) == 1 and self.load(TIMER) == 0xffffffff
                  and (self.timers[-1] == (CANCEL, self.now)) == (not self.timer_first), "next request")
        Watch.check_original(self)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for timer in (False, True):
        class Probe(Control):
            timer_first = timer

        for r in run_pair(Probe, data, packets, "queued", CASES["queued"]):
            runs += 1
        print("PASS: explicit resume at", r.now, "ms, completed wrappers", len(r.finishes))
        del r
        collect()
    v.require(runs == 4, "resume coverage")
    print("PASS: 4 suspended callers, 2 idle callbacks and 4 explicit resumes to the next post")
    print("LIMIT: no source for a FileMgr resume is assumed. Clock and replies are supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
