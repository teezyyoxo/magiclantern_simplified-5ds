# SPDX-License-Identifier: GPL-2.0-or-later
"""V127. Drain the notice behind 22 with one unclaimed completion."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_client_gate import RECORD
from test_startup_usb_enable_credit import DONE, Enable, QUEUE, REGS
from test_startup_usb_enable_order import REPLY
from test_startup_usb_scan_consume import exercise
from test_startup_usb_scan_reply import LINE, PIN, REGISTERED, read, reply
from test_usb_replay import run, v


class Forward(Enable):
    final_sample = REPLY
    checking = False

    def step(self, cpu, pc, size, data):
        if self.checking and pc == LINE:
            cpu.reg_write(REGS[0], REGISTERED)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def consume_pair(self):
        super().consume_pair()
        self.code.extend([(0xfe49d0f2, 0xfe49d236), (0xfe572108, 0xfe5721c2),
                          (0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624)])
        for p, w in ((0x9f1c, 0), (0x9f20, 1), (RECORD+28, 0), (RECORD+60, 0)):
            self.store(p, w)
        self.checking = True
        self.drain_one(21, [read(24, REPLY), (PIN, (REGISTERED,), 1), read(24, REPLY),
                            *reply((1, 0, 0, 0)), read(29, 0)])
        self.checking = False
        v.require(self.load(QUEUE+16) == 10 and self.client_posts == [3, 2, 2, 10]
                  and self.load(RECORD+60) == self.load(DONE+8) == 1, "forwarded with token intact")


if __name__ == "__main__":
    run("v127", exercise, [Forward], "4 notice deliveries left 4 enable signals pending behind duplicate opens")
