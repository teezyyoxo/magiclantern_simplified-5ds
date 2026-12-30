# SPDX-License-Identifier: GPL-2.0-or-later
"""V65. Compare the second conditional end with and without a saved operation."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R4, UC_ARM_REG_R5,
                               UC_ARM_REG_PC, UC_ARM_REG_R6, UC_ARM_REG_SP)

from test_startup_signal_callers import SAVED
from test_startup_usb_exchange import (ARM_TIMER, CANCEL, CASES, COUNT, CURRENT, DRIVER, FLAG,
                                        HELD, MODE, MSG, REGS, SP, TIMER, Joined, bundle,
                                        run_pair, services, stock, v, verify_v33)


class Close(Joined):
    def step(self, cpu, pc, size, data):
        if self.linking and pc in (0xfe4172c6, 0xfe41e766, 0xfe417362):
            self.cleanup_calls.append(pc)
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def pair(self, mode):
        if mode is None:
            return
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.cleanup_calls = []
        self.linking = True
        if mode == 1:
            self.setup_driver()
            self.code.append((0xfe2b4b28, 0xfe2b4b7c))
        self.inputs = iter(services((2,)))
        self.now += 1
        self.enter(0xfe2db0a7)
        self.dispatch(24)
        v.require(self.load(MODE) == 2 and self.load(TIMER) == 0xffffffff
                  and not self.load(SAVED) and not self.load(HELD), "pre-cleanup state")
        cpu = self.cpu
        if mode == 2:
            # Deliberate control. Stop immediately after the saved begin.
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, SP)
            self.slice(0xfe2b6f15, 0xfe2b6f20)
            v.require(self.load(SAVED) == self.load(HELD) == 1, "saved begin")
        self.worker, self.posts16 = [], []
        before, timers, calls = len(self.counts), len(self.timers), len(self.calls)
        count = self.load(COUNT)
        cpu.reg_write(UC_ARM_REG_R4, MSG+768)
        cpu.reg_write(UC_ARM_REG_R5, 0)
        cpu.reg_write(UC_ARM_REG_R6, 1)
        self.enter(0xfe2b4b29)
        self.dispatch(25, 0xfe2b4b78)
        active = mode == 2
        v.require(not self.load(FLAG) and not self.load(MODE) and not self.load(DRIVER+56)
                  and self.load(SAVED) == self.load(HELD) == int(active)
                  and not self.posts16 and self.load(TIMER) == 0xffffffff, "clear before end")
        self.store(CURRENT+4, 1)
        self.slice(0xfe2b4b79, 0xfe2b4b7c)
        self.linking = False
        self.check_release(active, count, before, timers, calls)
        self.check_cleanup()

    def timer_effect(self, active, count):
        if not active or count:
            return [], 0xffffffff
        return [(ARM_TIMER, self.now)], 49

    def check_cleanup(self):
        v.require(self.frees == [24, 25] and self.callbacks == [(ARM_TIMER, 2), (CANCEL, 2)]
                  and self.cleanup_calls == [0xfe4172c6, 0xfe41e766, 0xfe417362],
                  "cleanup order")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Close, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "close coverage")
    print("PASS: 4 starts, 8 cleanup paths, 4 saved ends and 2 timer requests")
    print("LIMIT: explicit cleanup and interrupted begin. Natural overlap remains unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
