# SPDX-License-Identifier: GPL-2.0-or-later
"""V56. Follow the registered sample request through event dispatch and task sleep."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1

from test_services import STOP
from test_startup_drain import (AFTER, BASE, BLOCK, CURRENT, DMA, END, EVENT, EXTRA, FLAG,
                                MORE, OWNER, PATTERNS, PORT, REFERENCE, SAMPLE, SLOT, SWITCH,
                                VERDICT, Drain, Measured, Pipeline, bundle, stock, v, verify_v33)

ACQUIRE, RELEASE = 0xfe3ddc38, 0xfe3ddc00
COUNT, TIMER, MARK = BASE+128, BASE+124, BASE+112
REGISTER, TRIGGER, INIT = 0xfe46587a, 0xfe3e0279, 0xfe2f2063
ARM_TIMER, CANCEL = 0xfe46d90c, 0xfe46d97e
CODE = [(0xfe3e0278, 0xfe3e028c), (0xfe3ddbe2, 0xfe3ddc84), (0xfe2f2062, 0xfe2f2074)]
# Index for a repeat request during the sweep, request after the task sleeps.
CASES = {"once": (None, False), "during": (256, False), "after": (None, True),
         "both": (511, True)}


class Repeat(Drain):
    live = False

    def blocked(self):
        self.index, self.later = CASES[self.profile_name]
        self.profile_name = "early"
        self.registration, self.skipped = [], 0
        self.signals, self.ends, self.timers, self.diagnostics = [], [], [], []
        self.sample_index = self.logs = 0
        with self.allow(*EXTRA, *MORE):
            Pipeline.blocked(self)

    def step(self, cpu, pc, size, data):
        if self.running_dma and pc == REGISTER and cpu.reg_read(UC_ARM_REG_R1) == TRIGGER:
            self.registration.append((cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_LR)))
        if self.running_dma and pc == 0xfe3e0314 and not self.live and not self.ends:
            self.live = True
            self.code = [*self.code, *CODE]
            del self.supplied[ACQUIRE], self.supplied[RELEASE]
            # Run the paired counter updates. Supply the tail exit from
            # the critical section, timer services and diagnostic output.
            self.supplied[0xfe3f3daa] = ((), 0)
            self.supplied[ARM_TIMER] = ((4000, 0xfe3ddbe3, 0xfe3ddbe3, 0), 49)
            self.supplied[CANCEL] = ((49,), 0)
            self.supplied[0xfe3f44c8] = ((SAMPLE,), 0)
            self.supplied[0xfe465788] = ((), 0)
        if self.live:
            if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
                return
            if pc == 0xfe3e03f2:
                self.skipped += 1
            if pc == 0xfe3df180 and self.ends:
                v.require(self.later and self.load(EVENT+8) == 32 and self.load(MARK) == 1,
                          "second entry")
                return
            if pc in (ARM_TIMER, CANCEL) and self.now >= 42:
                self.timers.append((pc, self.now))
            if pc in (0xfe3e07a0, 0xfe3e0284):
                v.require(cpu.reg_read(UC_ARM_REG_R0) == self.load(BASE+24), "event target")
                self.signals.append((self.now, cpu.reg_read(UC_ARM_REG_R1), self.load(COUNT)))
            if pc == 0xfe465788:
                self.logs += 1
            if pc in (VERDICT, 0xfe3df388):
                v.require(cpu.reg_read(UC_ARM_REG_R0) == self.results[self.sample_index]
                          and self.load(EVENT+8) == 32, "sample comparison")
                self.sample_index += 1
            if pc == AFTER and self.sample_index:
                self.ends.append((self.now, self.load(EVENT+8), self.load(COUNT), self.load(MARK)))
                self.diagnostics.append(self.logs)
                self.logs = 0
            if pc == END and self.ends:
                cpu.emu_stop()
                return
        Pipeline.step(self, cpu, pc, size, data)

    def sweep(self, pattern, post=None):
        rows, _, _, checks, _ = PATTERNS[pattern]
        self.results = b"".join(rows)+bytes(int(s != "equal") for s in checks)
        self.sample_index = 0
        pc = SWITCH
        for i, result in enumerate(self.results):
            v.require(pc == SWITCH and self.load(CURRENT) == OWNER and self.load(SLOT+24) == DMA
                      and self.sample_index == i and self.load(BLOCK) == SAMPLE, "sample wait")
            if i == post:
                v.require(self.inject(TRIGGER) == STOP and self.load(EVENT+8) == 32,
                          "request during sweep")
            self.copy(SAMPLE, REFERENCE, 292)
            if result:
                self.store(SAMPLE, self.load(SAMPLE) ^ 1)
            self.store(PORT+52, 0)
            self.deliver(False)
            v.require(self.resume_dma() == SWITCH and self.load(SLOT+48) == DMA, "block wait")
            self.deliver(True)
            pc = self.resume_dma()
        v.require(pc == END and self.sample_index == len(self.results) and not self.load(EVENT+8),
                  "finished sweep")
        self.live = False
        v.require(self.execute_slice(END | 1) == SWITCH and self.load(CURRENT) == OWNER, "task sleep")
        self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
        self.live = True

    def verify_stop(self):
        Pipeline.verify_stop(self)
        v.require(self.registration == [(0xfe3e0558, 0xfe3e03dd)] and
                  self.cpu.mem_read(0xfe3e0558, 12) == b"fpga_tuning\0", "registered trigger")
        self.sweep("center", self.index)
        v.require(self.inject(INIT) == STOP and self.load(MARK) == self.load(FLAG) == 1
                  and self.skipped == 1 and not self.load(EVENT+8), "repeat initialization")
        if self.later:
            pc = self.inject(TRIGGER)
            if pc == SWITCH:
                self.task_contexts[OWNER] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
            v.require(pc == SWITCH and self.load(CURRENT) == DMA, "sample wake")
            v.require(self.resume_dma() == SWITCH and self.load(CURRENT) == OWNER, "new sample wait")
            v.require(self.execute_slice(self.start_task(OWNER)) == STOP, "request return")
            self.sweep("uniform")
        self.check_events()
        if self.index is None and not self.later:
            # Deliver the registered timer callback at its requested delay.
            # Stop at task selection, before the bit 8 service runs.
            self.now += 4000
            pc = self.inject(0xfe3ddbe3)
            v.require(pc == SWITCH and self.load(CURRENT) == DMA and self.load(EVENT+8) == 8
                      and self.load(MARK) == 1, "timer event")
        self.live = False

    def check_events(self):
        retained = int(self.index is not None)
        signals = [(42, 32, 2)]
        ends = [(1581, 0, retained, 1)]
        timers = [] if retained else [(ARM_TIMER, 1581)]
        if retained:
            signals.append((42+3*self.index, 32, 2))
        if self.later:
            signals.append((1581, 32, 1+retained))
            ends.append((3117, 0, retained, 1))
            if not retained:
                timers.extend([(CANCEL, 1581), (ARM_TIMER, 3117)])
        v.require(self.signals == signals and self.ends == ends
                  and self.diagnostics == ([0, 509] if self.later else [0]), "sampling events")
        v.require(self.timers == timers and self.load(COUNT) == retained
                  and self.load(TIMER) == (0xffffffff if retained else 49), "timer balance")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = signals = sweeps = 0
    for label in CASES:
        class Probe(Repeat):
            profile_name = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                signals += len(r.signals)
                sweeps += len(r.ends)
            else:
                raise AssertionError("missing task observation")
        print("PASS:", label, "2 starts, sample events", r.signals, "sweep ends", r.ends,
              "diagnostic calls", r.diagnostics)
    v.require((runs, signals, sweeps) == (8, 16, 12), "event coverage")
    print("PASS: 8 scheduler starts, 16 sample requests, 12 sweeps and 8 guarded initializations")
    print("LIMIT: supplied callback invocation, timer service, task contexts, clock and device data.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
