# SPDX-License-Identifier: GPL-2.0-or-later
"""V215. Dispatch the sixth packet on the saved alternate client stack."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_client_gate import DECODE, LOOP, RECORD
from test_startup_usb_delayed_client import OBJ, TEMPLATE
from test_startup_usb_exchange import DRIVER, MSG, QUEUE, REGS
from test_startup_usb_resume_outcome import DONE, ResumeTrace, exercise, state
from test_usb_replay import run, v


SECOND = OBJ+128


class Sixth(ResumeTrace):
    def step(self, cpu, pc, size, data):
        if self.consuming_client and self.packet_index == 6:
            a, b, c = (cpu.reg_read(reg) for reg in REGS[:3])
            if pc == 0xfe3f4508 and a == 84:
                result = SECOND
            elif pc == 0xfe3f44e8 and a == SECOND:
                v.require(b == TEMPLATE and c == 84, "fresh client storage")
                cpu.mem_write(a, bytes(cpu.mem_read(b, c)))
                result = a
            else:
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def cleanup(self):
        super().cleanup()
        self.after_alternate = self.cpu.context_save()

    def reopen(self):
        self.slice(LOOP+1, DECODE)
        v.require(self.packet_index == 6 and self.load(RECORD+32) == OBJ
                  and self.load(DONE+8) == 1 and not self.load(DRIVER+8), "open after stop")
        self.slice(DECODE+1, 0xfe49d766)
        v.require(self.load(DRIVER+8) == self.load(DONE+8) == 1
                  and self.load(QUEUE+16) == 0x1000a and self.load(MSG) == 22
                  and self.load(RECORD+32) == SECOND and self.load(SECOND+64) == 42
                  and self.load(SECOND+80) == self.load(OBJ+80) == self.load(TEMPLATE+80)
                  and state(self) == (2, 2, 2, 2), "second enable queued")

    def drain_manager(self, count):
        super().drain_manager(count)
        main = self.cpu.context_save()
        self.cpu.context_restore(self.after_alternate)
        self.consuming_client = True
        self.reopen()
        self.consuming_client = False
        self.cpu.context_restore(main)


if __name__ == "__main__":
    run("v215", exercise, [Sixth], "4 sixth packet deliveries and 4 new enable posts before waiting")
