# SPDX-License-Identifier: GPL-2.0-or-later
"""V60. Check activity after both startup posts, task sleep and a later request."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import STACK
from test_startup_concurrent import TIMER
from test_startup_fpga import POOL, REQUESTS
from test_startup_resample import AFTER, ARM_TIMER, END
from test_startup_workers import (CANCEL, COUNT, CURRENT, DEC, EVENT, FILE_THREAD, HEAD, INC,
                                  ONE, POSTER, SECOND, STOP, SWITCH, TWO, Workers, bundle,
                                  run_pair, stock, v, verify_v33)

# Same startup and block services as the worker tests. Vary the duration
# of the second setup or of the individual sampling transfers.
CASES = {"combined": (47, 0, 2, 2), "separate": (38, 4, 38, 8)}


class Outstanding(Workers):
    after = False

    def init_objects(self):
        super().init_objects()
        self.endings, self.extra = [], []

    def step(self, cpu, pc, size, data):
        if not self.running_dma or self.reporting:
            return super().step(cpu, pc, size, data)
        if self.after and pc == 0xfe3df90c:
            ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
            self.extra.append((self.now, ptr, self.load(ptr+8), self.load(COUNT)))
            return
        if self.after and pc == 0xfe3dd5dc:
            self.extra.append((self.now, pc, self.load(COUNT)))
        if pc == AFTER and self.sampling:
            v.require(self.samples == 512 and self.load(CURRENT) == TWO, "complete sweep")
            self.endings.append((self.now, self.load(EVENT+32), self.load(COUNT), len(self.finishes)))
            self.sampling = False
            self.samples = 0
        if pc == END and len(self.posts) == 2 and self.endings and not self.after and not self.sampling:
            cpu.emu_stop()
            return
        super().step(cpu, pc, size, data)

    def at_return(self):
        # Keep FileMgr at its return after posting. Continue only the
        # already requested work through the last comparison and release.
        v.require(self.sampling and len(self.posts) == 2, "second post")
        for _ in range(1100):
            v.require(self.load(CURRENT) == FILE_THREAD, "file activity")
            self.advance_clock()
            v.require(self.load(CURRENT) == TWO, "sampling activity")
            pc = self.execute_slice(self.start_task(TWO), END)
            if pc == END:
                return
            v.require(pc == SWITCH, "controller wait")
            self.save_worker()
        raise AssertionError("sampling limit")

    def save_worker(self):
        self.task_contexts[TWO] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))

    def check_result(self):
        combined = self.profile == "combined"
        retained = int(combined)
        last = 2623 if combined else 11114
        timer = 0xffffffff if combined else 49
        v.require(self.diagnostic is None and self.joint is None and self.cpu.reg_read(UC_ARM_REG_PC) == END
                  and self.load(COUNT) == retained and self.load(TIMER) == timer
                  and self.now == last and not self.load(HEAD) and self.next_irq is None,
                  "final activity")
        if combined:
            posts = [(1087, POSTER, 1, 0), (1142, FILE_THREAD, 2, 18)]
            sweeps = [(1087, 38, 1)]
            endings = [(2623, 0, 1, 38)]
            times = list(range(1006, 1043, 2))
            v.require(self.counts[-3:] == [(1087, INC, 0), (1142, INC, 1), (2623, DEC, 2)]
                      and self.timers[-1] == (CANCEL, 1087), "combined count")
        else:
            posts = [(1090, POSTER, 2, 0), (6506, FILE_THREAD, 1, 0)]
            sweeps = [(1114, 19, 1), (6506, 38, 1)]
            endings = [(5722, 4, 1, 20), (11114, 0, 0, 38)]
            times = [1114, *range(5760, 6407, 38)]
            v.require(self.counts[-2:] == [(6506, INC, 0), (11114, DEC, 1)]
                      and self.timers[-2:] == [(CANCEL, 6506), (ARM_TIMER, 11114)], "separate count")
        v.require(self.posts == posts and self.sweeps == sweeps and self.endings == endings
                  and self.finishes[19:] == times and len(self.requests_seen) == 38,
                  "two-post schedule")
        self.short_request(last, retained, timer)

    def check_sleep(self):
        v.require(self.load(CURRENT) == FILE_THREAD and self.load(EVENT) == ONE
                  and self.load(EVENT+24) == TWO and not self.load(EVENT+8) and not self.load(EVENT+32)
                  and self.load(SECOND+16) == 32 and self.load(SECOND+60) == 32+(32 << 16)
                  and not self.load(HEAD), "both workers waiting")

    def short_request(self, sent, retained, timer):
        cpu = self.cpu
        self.after = True
        v.require(self.execute_slice(END | 1) == SWITCH, "sleep after sampling")
        self.save_worker()
        self.check_sleep()
        before = len(self.timers)
        # A controlled short request on a separate stack after the worker
        # sleeps. The callback and activity release run in the DMA task.
        self.store(STACK-16384, 0)
        v.require(self.inject(0xfe3de1d9, *REQUESTS[0], 0) == SWITCH
                  and self.load(CURRENT) == TWO and self.load(COUNT) == retained+1, "wake")
        self.task_contexts[FILE_THREAD] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        v.require(self.execute_slice(self.start_task(TWO)) == SWITCH, "short wait")
        self.save_worker()
        v.require(self.load(CURRENT) == FILE_THREAD and self.execute_slice(self.start_task(FILE_THREAD)) == STOP,
                  "submit return")
        self.advance_clock()
        v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                  "callback and sleep")
        self.check_sleep()
        end = sent+self.second
        expected = [] if retained else [(CANCEL, sent), (ARM_TIMER, end)]
        v.require(self.extra == [(sent, POOL+16*19, 0xfe3dd5dd, retained+1),
                                 (end, 0xfe3dd5dc, retained+1)]
                  and self.counts[-2:] == [(sent, INC, retained), (end, DEC, retained+1)]
                  and self.timers[before:] == expected and self.load(TIMER) == timer
                  and self.load(COUNT) == retained and self.now == end, "later work")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    starts = sweeps = 0
    for name, times in CASES.items():
        for r in run_pair(Outstanding, data, packets, name, times):
            starts += 1
            sweeps += len(r.endings)
        print("PASS:", name, "2 starts, sweep ends", r.endings, "later count", r.load(COUNT))
    v.require((starts, sweeps) == (4, 6), "activity coverage")
    print("PASS: 4 starts, 8 startup posts, 6 sweeps and 4 later completions")
    print("LIMIT: simulated reply times, timer services and later request. FileMgr held after posting.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
