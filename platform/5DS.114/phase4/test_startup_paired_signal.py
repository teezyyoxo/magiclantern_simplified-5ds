# SPDX-License-Identifier: GPL-2.0-or-later
"""V63. Compare conditional and unconditional bit-16 producers after both startup posts."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP

from test_services import STACK
from test_startup_queued_report import Watch
from test_startup_resample import ARM_TIMER
from test_startup_worker_events import (BASE, CASES, CLEAR, COUNT, CURRENT, EVENT, FILE_THREAD,
                                        FQUEUE, HEAD, IDLE, REGS, SET, STOP, SWITCH, TIMER, TWO,
                                        WAIT, WAKE, Resume, bundle, run_pair, stock, v, verify_v33)
from test_startup_workers import CANCEL, DEC, INC

MODE, SAVED, HELD = 0x52f4, 0x9da4, BASE+0xa4
PAIR = [(0xfe311b20, 0xfe311b48), (0xfe3de18e, 0xfe3de1d8),
        (0xfe2b6eda, 0xfe2b6eea), (0xfe2b6f14, 0xfe2b6f20)]


class Paired(Resume):
    pairing = False

    def check_original(self):
        # Keep the write watch through both pairs.
        pass

    def step(self, cpu, pc, size, data):
        if self.pairing:
            if pc in (WAKE, CLEAR, WAIT):
                v.require(self.load(CURRENT) == TWO, "different worker")
                if pc != WAKE:
                    v.require(cpu.reg_read(REGS[0]) == self.live
                              and cpu.reg_read(REGS[1]) == (16 if pc == CLEAR else 63),
                              "worker event arguments")
                self.worker.append(pc)
            if pc == SET:
                self.posts16.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]),
                                     self.load(COUNT), self.load(HELD)))
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        cpu = self.cpu
        active = mode != 1
        count = self.load(COUNT)
        before, timers, calls = len(self.counts), len(self.timers), len(self.calls)
        self.posts16, self.worker = [], []
        self.now += 1
        self.store(CURRENT+4, 1)
        if mode is None:
            v.require(self.inject(0xfe311b21) == STOP, "unconditional begin")
        else:
            # Supply mode. Execute the caller's conditional begin and flag store.
            # The intervening operation and elapsed time are outside this test.
            self.store(MODE, mode)
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
            v.require(self.execute_slice(0xfe2b6f15, 0xfe2b6f20) == 0xfe2b6f20
                      and self.load(SAVED) == int(active), "conditional begin")
        v.require(self.load(HELD) == int(active) and len(self.counts) == before
                  and not self.posts16, "begin state")
        v.require(self.inject(0xfe311b45 if mode is None else 0xfe2b6edb) == STOP
                  and not self.load(SAVED) and not self.load(HELD), "end state")
        expected = [(self.now, INC, count), (self.now, DEC, count+1)] if active else []
        timer_calls = [(CANCEL, self.now), (ARM_TIMER, self.now)] if active and not count else []
        v.require(self.counts[before:] == expected and self.timers[timers:] == timer_calls
                  and self.posts16 == ([(self.live, 16, count+1, 0)] if active else [])
                  and self.load(EVENT+32) == 16*active, "signal and activity")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        if active:
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                      "worker selection")
            self.save_worker()
        v.require(self.worker == ([WAKE, CLEAR, WAIT] if active else [])
                  and self.load(CURRENT) == IDLE and self.load(FQUEUE) == FILE_THREAD
                  and self.load(EVENT+24) == self.load(EVENT+28) == TWO and not self.load(EVENT+32)
                  and len(self.calls) == calls and not self.load(HEAD) and self.next_irq is None
                  and self.load(TIMER) == (0xffffffff if count else 49)
                  and self.load(COUNT) == count, "unchanged waits and count")

    def check_result(self):
        super().check_result()
        self.live = self.load(BASE+24)
        v.require(self.live != self.old_event and not self.load(HELD), "initial event and flag")
        self.cpu.mem_map(0x9000, 4096)
        self.pairing = True
        self.code.extend(PAIR)
        for mode in (1, 2, None):
            self.pair(mode)
        Watch.check_original(self)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Paired, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "pair coverage")
    print("PASS: 4 starts, 4 inactive pairs, 8 current signals and 8 worker clears")
    print("LIMIT: explicit calls at idle, supplied mode and deferred dispatch. No shutdown assumed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
