# SPDX-License-Identifier: GPL-2.0-or-later
"""V152. Run the queued stop after its caller has returned."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_exchange import REGS, SIGNAL
from test_startup_usb_stop_consumer import DONE, QUEUE, StopWait, exercise
from test_usb_replay import run, v


class StopWorker(StopWait):
    stopping = False

    def step(self, cpu, pc, size, data):
        if self.stopping and pc == 0xfe52a552:
            v.require(cpu.reg_read(REGS[0]) == 49, "stop service argument")
            self.stop_calls += 1
            cpu.reg_write(REGS[0], 0)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def run_stop(self):
        prior = len(self.actions)
        self.stopping, self.stop_calls = True, 0
        self.store(0xa9c8, 0)
        self.drain_one(23, [])
        self.stopping = False
        v.require(self.stop_calls == 1 and self.load(0xa9c8) == 1
                  and self.actions[prior:].count((SIGNAL, self.done, None)) == 1
                  and self.load(QUEUE+16) == 10, "stop completion")

    def consume_pair(self):
        super().consume_pair()
        self.run_stop()
        v.require(self.load(DONE+8) == 1, "new stop signal")
        self.tokens_left = 1


if __name__ == "__main__":
    run("v152", exercise, [StopWorker], "4 command 23 turns replaced the signals consumed by direct stop")
