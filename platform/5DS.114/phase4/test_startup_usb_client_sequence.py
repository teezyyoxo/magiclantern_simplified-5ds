# SPDX-License-Identifier: GPL-2.0-or-later
"""V109. Leave the startup callbacks installed across an immediate timeout."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_usb_client_queue import ALT, CALLBACK, OWNER, START_CODE
from test_startup_usb_client_switch import exercise
from test_startup_usb_exchange import DONE, DRIVER, FINISH, REGS, SEND, STOP
from test_startup_usb_immediate import Immediate
from test_usb_replay import run, v

BUFFER = 0x389000


class Registered(Immediate):
    watching = False

    def step(self, cpu, pc, size, data):
        if self.watching:
            if pc == FINISH:
                # Execute the state dispatch instead of the V65 service return.
                self.state_dispatches += 1
                return
            if pc in (0xfe326180, 0xfe3f44e8, SEND):
                a, b, c = (cpu.reg_read(reg) for reg in REGS[:3])
                if pc == 0xfe326180 and a == 82:
                    result = BUFFER+64*len(self.client_posts)
                    self.slot_address = result
                elif pc == 0xfe3f44e8 and a == self.slot_address:
                    v.require(c == 36, "client packet length")
                    cpu.mem_write(a, bytes(cpu.mem_read(b, c)))
                    result = a
                elif pc == SEND and a == 81:
                    v.require(b == self.slot_address, "client packet pointer")
                    self.client_posts.append(self.load(b))
                    self.slot_address = 0
                    result = 0
                else:
                    return super().step(cpu, pc, size, data)
                cpu.reg_write(REGS[0], result)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        super().step(cpu, pc, size, data)

    def register_client(self):
        for page in (0x30000, BUFFER):
            if not any(lo <= page <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(page, 4096)
        self.code.extend([*START_CODE, (FINISH, FINISH+14)])
        self.store(ALT, 0)
        self.store(OWNER, 1)
        self.store(OWNER+4, 81)
        self.store(OWNER+16, 82)
        self.client_posts, self.slot_address, self.state_dispatches = [], 0, 0
        self.watching = True
        v.require(self.inject(0xfe310e31, CALLBACK, 0) == STOP
                  and self.load(DRIVER+96) == self.load(ALT+48) == CALLBACK, "registration")

    def release_sender(self):
        self.register_client()
        v.require(self.client_posts == [3, 3], "initial close pair")
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        v.require(self.load(DRIVER) == self.load(DONE+8) == 1
                  and self.client_posts == [3, 3] and not self.state_dispatches, "no independent open")
        self.resume_control()
        v.require(self.state_dispatches == 1 and self.client_posts == [3, 3, 2]
                  and self.load(DONE+8) == 1, "open only after explicit resume")
        self.watching = False


if __name__ == "__main__":
    run("v109", exercise, [Registered], "4 suspended callers and 4 opens after explicit resume")
