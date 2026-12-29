# SPDX-License-Identifier: GPL-2.0-or-later
"""V54. Separate the interrupt status, semaphore result and next sample."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_services import REGS, STOP
from test_startup_followup import BLOCK, EXTRA, SAMPLE, VERDICT, Followup
from test_startup_pipeline import (BASE, CURRENT, DMA, EVENT, FLAGS, OWNER, PORT, SLOT, SWITCH,
                                   Measured, Pipeline, bundle, stock, v, verify_v33)
from test_startup_sweep import REFERENCE

CASES = {
    # Supplied status words, recorded flags, local restart times, stop time.
    "normal": ((1, 1), (0, 0), [], 48),
    "first": ((2, 1), (1, 1), [45, 50], 52),
    "second": ((1, 2), (0, 1), [48], 50),
    "both": ((2, 2), (1, 1), [45, 50], 52),
}


class Pair(Followup):
    checking = False

    def blocked(self):
        self.status, self.flags, self.restarts, self.end_ms = CASES[self.profile_name]
        self.profile_name = "early"
        self.signals = []
        self.results = []
        self.timings = []
        with self.allow(*EXTRA, (0xfe3df1fc, 0xfe3df20a)):
            Pipeline.blocked(self)

    def step(self, cpu, pc, size, data):
        if self.checking:
            if pc == 0xfe3df104:
                self.signals.append((cpu.reg_read(REGS[0]), self.load(BASE+20)))
            if pc == 0xfe3de0a6:
                self.timings.append(self.now)
            if pc == VERDICT:
                self.results.append(cpu.reg_read(REGS[0]))
                if len(self.results) == 2:
                    cpu.emu_stop()
                    return
        Pipeline.step(self, cpu, pc, size, data)

    def wake(self, status=None):
        if status is None:
            self.deliver(False)
        else:
            self.now += 1
            self.store(CURRENT+4, 1)
            self.store(BLOCK+20, status)
            self.inject(0xfe3dfdd7)
            self.store(CURRENT+4, 0)
            self.inject(0x80000a97)
        v.require(self.load(CURRENT) == DMA, "sample task wake")
        self.cpu.emu_start(self.start_task(DMA), STOP, count=100000)
        pc = self.cpu.reg_read(UC_ARM_REG_PC)
        v.require(pc in (SWITCH, VERDICT) and not self.pending, "sample execution boundary")
        if pc == SWITCH:
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
            v.require(self.load(CURRENT) == OWNER, "sample returned to wait")
        return pc

    def verify_stop(self):
        Pipeline.verify_stop(self)
        self.checking = True
        self.supplied[0xfe3f3e0c] = ((), 0)
        for i, status in enumerate(self.status):
            self.copy(SAMPLE, REFERENCE, 292)
            if i == 1:
                self.store(SAMPLE, self.load(SAMPLE) ^ 1)
            self.store(PORT+52, 0)
            v.require(self.load(SLOT+24) == DMA and self.wake() == SWITCH
                      and self.load(SLOT+48) == DMA, "separate sample wait")
            pc = self.wake(status)
            v.require(self.signals == [(0, f) for f in self.flags[:i+1]], "sample status")
            if self.flags[i]:
                v.require(pc == SWITCH and self.load(SLOT+24) == DMA, "readiness wait")
                self.store(PORT+52, 17 << 8)
                pc = self.wake()
            v.require(len(self.results) == i+1, "sample count")
        self.checking = False
        v.require(pc == VERDICT and self.results == [0, 1] and self.timings == self.restarts
                  and self.now == self.end_ms and self.load(EVENT+8) == 32
                  and self.load(BASE+20) == self.flags[-1], "sample pair")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    pairs = restarts = 0
    for label in CASES:
        class Probe(Pair):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                pairs += 1
                restarts += len(r.timings)
            else:
                raise AssertionError("missing pair observation")
        print("PASS:", label, "16 starts, takes and flags", r.signals, "restart times", r.timings)
    v.require((pairs, restarts) == (64, 80), "status coverage")
    print("PASS: 64 sample pairs, 128 successful takes, 80 local reinitializations")
    print("LIMIT: two samples, supplied interrupt status and data, readiness on the first retry.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
