# SPDX-License-Identifier: GPL-2.0-or-later
"""V227. Run the alternate shutdown inside the actual sixth packet turn."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_client_queue import ALT
from test_startup_usb_exchange import GIVE, TAKE
from test_startup_usb_sixth_decode import (DONE, DRIVER, LOOP, MSG, QUEUE, RECORD, REGS, SECOND,
                                           Sixth, exercise)
from test_usb_replay import run, v


class GeneratedClose(Sixth):
    def step(self, cpu, pc, size, data):
        if self.consuming_client and self.packet_index == 6:
            if pc == 0xfe324536:
                return
            if pc in (TAKE, GIVE) and cpu.reg_read(REGS[0]) == 101:
                if pc == TAKE:
                    v.require(not cpu.reg_read(REGS[1]), "alternate lock")
                cpu.reg_write(REGS[0], 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        super().step(cpu, pc, size, data)

    def reopen(self):
        self.code.append((0xfe324536, 0xfe3245ec))
        self.resources.update({0xfe3f4440: 7, 0xfe3f4448: 0})
        self.watching = True
        super().reopen()
        v.require(self.client_posts == [3, 2, 10, 3, 2, 2, 3] and not self.load(ALT)
                  and self.load(ALT+8) == 1, "seventh packet is a close")
        self.slice(0xfe49d767, LOOP)
        v.require(self.client_waits[-1] == (self.done, 10000, 1) and not self.load(DONE+8)
                  and self.load(RECORD+32) == SECOND and self.load(DRIVER+8) == 1
                  and self.load(QUEUE+16) == 0x1000a and self.load(MSG) == 22,
                  "stop signal consumed before second enable worker")
        self.tokens_left = 0
        self.watching = False


if __name__ == "__main__":
    run("v227", exercise, [GeneratedClose], "4 generated closes and 4 enable waits consuming the stop signal")
