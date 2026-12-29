# SPDX-License-Identifier: GPL-2.0-or-later
"""V62. Deliver a named tuning request after FileMgr and both workers sleep."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_file_resume import (ARM_TIMER, BASE, CASES, COUNT, CURRENT, EVENT, FILE_THREAD, FQUEUE,
                                      HEAD, IDLE, REGS, STOP, SWITCH, TIMER, TWO, Resume,
                                      bundle, run_pair, stock, v, verify_v33)
from test_startup_queued_report import Watch
from test_startup_tuning import DISPATCH, TRIGGER
from test_startup_workers import CANCEL, DEC, INC, TABLE

SET = 0xfe3f44a8


class LaterTuning(Resume):
    tuning = False

    def check_original(self):
        # Keep the watch through the third post and the final wait.
        pass

    def step(self, cpu, pc, size, data):
        if self.tuning:
            if pc == 0xfe4658d4:
                self.lookup.append(cpu.reg_read(REGS[2]))
            if pc == TRIGGER-1:
                self.indirect.append(cpu.reg_read(UC_ARM_REG_LR))
            if pc == SET:
                self.signals.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
        super().step(cpu, pc, size, data)

    def check_result(self):
        super().check_result()
        combined = self.profile == "combined"
        retained = int(combined)
        self.lookup, self.indirect, self.signals = [], [], []
        self.tuning = True
        self.now += 1
        start = self.now
        finish = start+512*(self.sample_ms+1)
        before = len(self.timers)
        live = self.load(BASE+24)
        v.require(live != self.old_event and finish == (4160 if combined else 15723), "later start")
        # Supply the name in separate storage. The actual registry resolves
        # it. Defer scheduling until after the callback returns.
        self.cpu.mem_write(TABLE+96, b"fpga_tuning\0")
        self.store(CURRENT+4, 1)
        v.require(self.inject(DISPATCH, TABLE+96) == STOP and self.lookup == [TRIGGER]
                  and self.indirect == [0xfe4658d7] and self.signals == [(live, 32)]
                  and self.load(COUNT) == retained+1 and self.load(EVENT+32) == 32
                  and self.load(TIMER) == 0xffffffff, "named dispatch")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        for i in range(1025):
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH
                      and self.load(CURRENT) == IDLE and self.load(FQUEUE) == FILE_THREAD,
                      "later worker selection")
            self.save_worker()
            if i < 1024:
                v.require(self.load(HEAD) == TWO+40, "later controller or block wait")
                self.advance_clock()
        expected = [] if combined else [(CANCEL, start), (ARM_TIMER, finish)]
        v.require(self.now == finish and self.endings[-1] == (finish, 0, retained, 38)
                  and self.counts[-2:] == [(start, INC, retained), (finish, DEC, retained+1)]
                  and self.timers[before:] == expected and self.load(COUNT) == retained
                  and self.load(TIMER) == (0xffffffff if combined else 49), "later activity")
        v.require(self.signals == [(live, 32)] and self.load(EVENT+24) == self.load(EVENT+28) == TWO
                  and not self.load(EVENT+32) and not self.load(HEAD) and self.next_irq is None
                  and self.load(FQUEUE+16) == 2000, "final sleep")
        Watch.check_original(self)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(LaterTuning, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final ms", r.now, "retained", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "later sweep coverage")
    print("PASS: 4 named lookups, 2048 extra comparisons and 4 unchanged original events")
    print("LIMIT: supplied lookup time and completions. No independent producer is assumed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
