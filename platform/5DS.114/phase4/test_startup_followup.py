# SPDX-License-Identifier: GPL-2.0-or-later
"""V53. Continue the first event-32 sample after successful startup cleanup."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0

from test_startup_pipeline import (CURRENT, DMA, EVENT, FLAG, FLAGS, HEAD, IRQ, OWNER, PORT, QUEUE,
                                   SLOT, SWITCH, Measured, Pipeline, bundle, stock, v, verify_v33)

BLOCK, SAMPLE, VERDICT = 0xc8040000, QUEUE+0x800, 0xfe3df1fc
EXTRA = [(0xfe3dfdd6, 0xfe3dfe78), (0xfe3dffe8, 0xfe3e0000), (0xfe3df104, 0xfe3df14c),
         (0xfe3ddea0, 0xfe3ddf06), (0xfe3de072, 0xfe3de164), (0xfe3dde32, 0xfe3dde5e)]
# First ready poll after timeout (0 for no timeout, None for never),
# simulated word 37 differs, stop time in milliseconds.
CASES = {
    "early": (0, False, 44),
    "during": (0, False, 45),
    "changed": (0, True, 45),
    "waiting": (0, False, 44),
    "timeout": (1, False, 1046),
    "third": (3, True, 1070),
    "exhausted": (None, False, 1644),
    "different": (None, True, 1644),
}


class Followup(Pipeline):
    def blocked(self):
        self.arrival = self.profile_name
        self.profile_name = "early"
        self.ready, self.changed, self.end_ms = CASES[self.arrival]
        self.compared = self.polls = self.pauses = self.restarts = 0
        self.result = self.second_take = None
        with self.allow(*EXTRA):
            super().blocked()

    def step(self, cpu, pc, size, data):
        if self.running_dma and pc == 0xfe3df104:
            self.second_take = cpu.reg_read(UC_ARM_REG_R0)
        if self.running_dma and pc == 0xfe3df136:
            self.compared += 1
        if self.running_dma and pc == 0xfe3de0a6:
            v.require(self.second_take == 9 and self.now == 1044, "local restart")
            self.restarts += 1
        if self.running_dma and pc == 0xfe3de13e:
            self.polls += 1
            v.require(cpu.reg_read(UC_ARM_REG_R0) == (17 if self.polls == self.ready else 0),
                      "readiness poll")
        if self.running_dma and pc == 0xfe3de144:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 10, "retry delay")
            self.pauses += 1
        super().step(cpu, pc, size, data)

    def deliver(self, block):
        self.store(CURRENT+4, 1)
        if block:
            self.now += 1
            self.store(BLOCK+20, 1)
            self.inject(0xfe3dfdd7)
        else:
            self.now = self.next_irq
            self.next_irq = None
            self.store(PORT+16, 1)
            self.inject(IRQ)
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)

    def verify_stop(self):
        super().verify_stop()
        v.require(self.load(CURRENT) == OWNER and self.load(BLOCK) == SAMPLE
                  and self.load(BLOCK+4) == 292 and self.load(BLOCK+24) == 3, "sample setup")
        self.supplied[0xfe3f3e0c] = ((), 0)
        # Supply RAM contents independently of the interrupt schedule.
        # Keep the sequencer parked at its cleanup boundary throughout.
        self.copy(SAMPLE, 0xfe74be50, 292)
        if self.changed:
            self.store(SAMPLE+144, self.load(SAMPLE+144) ^ 1)
        if self.arrival == "early":
            self.deliver(True)
            v.require(self.load(CURRENT) == OWNER and self.load(SLOT+24) == DMA, "controller still waiting")
        self.deliver(False)
        v.require(self.load(CURRENT) == DMA, "controller wake")
        pc = self.execute_slice(self.start_task(DMA), VERDICT)
        if self.arrival != "early":
            v.require(pc == SWITCH and self.load(CURRENT) == OWNER and self.load(SLOT+48) == DMA
                      and self.load(HEAD) == DMA+40 and self.load(DMA+52) == 1
                      and self.load(DMA+56) == 44000000 and not self.compared, "block wait")
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
            if self.arrival == "waiting":
                v.require(self.second_take is None and self.now == self.end_ms, "pending sample")
                return
            if self.ready != 0:
                self.advance_clock()
            else:
                self.deliver(True)
            v.require(self.load(CURRENT) == DMA, "sample wake")
            pc = self.execute_slice(self.start_task(DMA), VERDICT)
        # Each unsuccessful poll can block twice, once on the controller
        # and once on the delay timer. The kernel chooses DMA on each wake.
        for _ in range(100):
            if pc == VERDICT:
                break
            v.require(pc == SWITCH and self.load(CURRENT) == OWNER and self.load(HEAD) == DMA+40,
                      "retry wait")
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
            if self.next_irq is None:
                self.advance_clock()
            else:
                self.store(PORT+52, (17 if self.polls+1 == self.ready else 0) << 8)
                self.deliver(False)
            v.require(self.load(CURRENT) == DMA, "local retry")
            pc = self.execute_slice(self.start_task(DMA), VERDICT)
        self.result = self.cpu.reg_read(UC_ARM_REG_R0)
        v.require(self.now == self.end_ms and self.restarts == int(self.ready != 0)
                  and self.polls == (50 if self.ready is None else self.ready)
                  and self.pauses == (50 if self.ready is None else max(0, self.ready-1)), "retry timing")
        v.require(pc == VERDICT and self.second_take == (9 if self.ready != 0 else 0)
                  and self.compared == (37 if self.changed else 73)
                  and self.result == int(self.changed) and not self.load(HEAD)
                  and self.load(EVENT+8) == 32 and self.load(FLAG) == 1
                  and self.load(SLOT+20) & 0xffffff == 0xff0000, "sample comparison")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    waiting = timeouts = compared = 0
    for label in CASES:
        class Probe(Followup):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1
                          and r.load(EVENT+8) == 32, "sequencer or event changed")
                waiting += int(r.second_take is None)
                timeouts += int(r.second_take == 9)
                compared += int(r.result is not None)
            else:
                raise AssertionError("missing sample observation")
        print("PASS:", label, "16 starts, ms", r.now, "polls", r.polls, "result", r.result)
    v.require((waiting, timeouts, compared) == (16, 64, 112), "sample coverage")
    print("PASS: 128 first samples, 16 pending and 112 compared including 64 after timeout")
    print("LIMIT: supplied interrupt schedule, buffer contents and peripheral reads. No hardware reset test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
