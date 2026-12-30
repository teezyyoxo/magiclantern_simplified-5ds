# SPDX-License-Identifier: GPL-2.0-or-later
"""V154. Complete stop between enqueue and the client take."""
from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_usb_exchange import SIGNAL
from test_startup_usb_stop_worker import DONE, Posted, REGS, exercise
from test_usb_replay import run, v


class EarlyStop(Posted):
    signal_return = None

    def step(self, cpu, pc, size, data):
        if self.stopping and pc == SIGNAL:
            self.signal_return = cpu.reg_read(UC_ARM_REG_LR) & ~1
        if self.stopping and pc == self.signal_return:
            self.result = cpu.reg_read(REGS[0])
        super().step(cpu, pc, size, data)

    def stop_wait(self):
        self.consuming_client = False
        self.result = None
        self.run_stop()
        v.require(self.signal_return == 0xfe49d594 and self.result == 0, "signal returned zero")
        v.require(self.load(DONE+8) == 1, "one signal after two workers")
        self.consuming_client = True
        self.take_stop()
        self.tokens_left = 0


if __name__ == "__main__":
    run("v154", exercise, [EarlyStop], "4 early stop turns left one signal each and 4 client waits drained it")
