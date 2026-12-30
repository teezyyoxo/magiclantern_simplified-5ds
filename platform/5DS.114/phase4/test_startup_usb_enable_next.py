# SPDX-License-Identifier: GPL-2.0-or-later
"""V128. Take the duplicate open and message 10 in their posted order."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_client_gate import DECODE, LOOP, RECORD
from test_startup_usb_delayed_client import OBJ, TEMPLATE
from test_startup_usb_driver_close import shutdown
from test_startup_usb_enable_handoff import DONE, Forward, QUEUE, REGS
from test_startup_usb_exchange import MSG
from test_startup_usb_scan_consume import exercise
from test_usb_replay import run, v


SECOND = OBJ+128


class NextWait(Forward):
    def step(self, cpu, pc, size, data):
        if self.consuming_client and pc == LOOP and self.packet_index == 2:
            self.client_context = cpu.context_save()
        if self.consuming_client and self.packet_index == 3:
            a, b, c = (cpu.reg_read(reg) for reg in REGS[:3])
            if pc == 0xfe3f4508 and a == 84:
                result = SECOND
            elif pc == 0xfe3f44e8 and a == SECOND:
                v.require(b == TEMPLATE and c == 84, "second template")
                cpu.mem_write(a, bytes(cpu.mem_read(b, c)))
                result = a
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        return super().step(cpu, pc, size, data)

    def consume_pair(self):
        super().consume_pair()
        saved = self.cpu.context_save()
        self.cpu.context_restore(self.client_context)
        self.consuming_client = True
        self.code.extend([(0xfe57289e, 0xfe572916), (0xfe310cde, 0xfe310d0c),
                          (0xfe49dd00, 0xfe49dd32)])
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, LOOP)
        v.require(self.packet_index == 3 and len(self.client_waits) == 1
                  and self.load(DONE+8) == 1 and self.load(QUEUE+16) == 10
                  and self.load(RECORD+32) == SECOND
                  and self.load(OBJ+80) == self.load(SECOND+80) == self.load(TEMPLATE+80), "duplicate open")
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, LOOP)
        self.consuming_client = False
        self.cpu.context_restore(saved)
        v.require(self.client_waits == [(self.done, 10000, 1)]*2 and self.packet_index == 4
                  and self.client_posts == [3, 2, 2, 10, 3] and not self.load(DONE+8)
                  and self.load(MSG) == 27 and self.load(RECORD+48) == 1, "enable signal consumed")
        self.drain_one(27, shutdown(True)[:-1])
        v.require(self.load(DONE+8) == 1 and self.load(QUEUE+16) == 10, "new pending signal")


if __name__ == "__main__":
    run("v128", exercise, [NextWait], "4 command 27 waits took enable signals and left 4 replacement signals")
