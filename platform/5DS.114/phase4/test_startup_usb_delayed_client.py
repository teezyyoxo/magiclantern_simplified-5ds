# SPDX-License-Identifier: GPL-2.0-or-later
"""V110 supplement. Delay client registration until after setup signals."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_client_gate import CLIENT, DECODE, LOOP, RECORD
from test_startup_usb_client_open import ENABLE, OPEN, TABLE, TEMPLATE
from test_startup_usb_client_sequence import BUFFER, Registered
from test_startup_usb_exchange import (CASES, DONE, DRIVER, MSG, QUEUE, REGS, RING, TAKE,
                                       bundle, run_pair, stock, v, verify_v33)
from test_startup_usb_late import REPORT

OBJ = BUFFER+512


class Delayed(Registered):
    consuming_client = False
    after_return = False

    def step(self, cpu, pc, size, data):
        if self.consuming_client:
            a, b, c = (cpu.reg_read(reg) for reg in REGS[:3])
            if pc == 0xfe572f2c:
                src = BUFFER+64*self.packet_index
                v.require(self.load(src) == self.client_posts[self.packet_index], "posted bytes")
                self.packet_index += 1
                cpu.mem_write(a, bytes(cpu.mem_read(src, 36)))
                result = 0
            elif pc == 0xfe3f4508 and a == 84:
                result = OBJ
            elif pc == 0xfe3f44e8 and a == OBJ:
                v.require(b == TEMPLATE and c == 84, "template")
                cpu.mem_write(a, bytes(cpu.mem_read(b, c)))
                result = a
            elif pc in self.resources:
                result = self.resources[pc]
            else:
                if pc == TAKE:
                    self.client_waits.append((a, b, self.load(DONE+8)))
                return super().step(cpu, pc, size, data)
            cpu.reg_write(REGS[0], result)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
            return
        super().step(cpu, pc, size, data)

    def consume_pair(self):
        self.code.extend([(CLIENT, 0xfe572476), (OPEN, CLIENT), (ENABLE, 0xfe310d4e),
                          (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                          (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                          (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680),
                          (0xfe49d738, 0xfe49d782)])
        self.resources = {0xfe3f43d8: 90, 0xfe3f43c8: 0, 0xfe3111c0: 0, 0xfe31117e: 0,
                          0xfe326e3c: 92, 0xfe326c98: 0, 0xfe326568: 94, 0xfe306238: 96,
                          0xfe326fce: 0, 0xfe2e4272: 0}
        saved = self.cpu.context_save()
        self.cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        self.cpu.reg_write(UC_ARM_REG_SP, BUFFER+4096)
        self.store(RECORD+32, 0)
        self.store(RECORD+36, 0)
        self.store(RECORD+40, 0)
        # As in V106, supply a successful driver client creation service.
        self.store(DRIVER+60, 42)
        self.consuming_client, self.packet_index, self.client_waits = True, 0, []
        # Carry the two posted buffers across the receive service in order.
        self.slice(CLIENT+1, DECODE)
        self.slice(DECODE+1, LOOP)
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, LOOP if self.after_return else REPORT)
        v.require(self.packet_index == 2, "consumed initial pair")
        if self.after_return:
            v.require(self.client_waits == [(self.done, 10000, 1)] and not self.load(DONE+8)
                      and self.load(RECORD+32) == OBJ and self.load(RECORD+36) == 1
                      and self.load(QUEUE+16) == 0x1000a and self.load(RING+4) == MSG
                      and self.load(MSG) == 22, "enable took the pending completion")
            self.tokens_left = 0
        else:
            v.require(self.cpu.reg_read(REGS[2]) == 0x52c and not self.load(OBJ+64)
                      and not self.client_waits and self.load(DONE+8) == 1
                      and self.load(QUEUE+16) == 10, "no handle before selector update")
        self.consuming_client = False
        self.cpu.context_restore(saved)

    def release_sender(self):
        self.expire_sender()
        self.finish_work()
        self.observe_late()
        self.register_client()
        v.require(self.client_posts == [3, 2] and self.load(TABLE) == 0,
                  "late registration with caller suspended")
        if not self.after_return:
            self.consume_pair()
            self.check_suspension()
        self.resume_control()
        v.require(self.client_posts == [3, 2, 2] and self.load(TABLE) == 2, "caller published mode")
        if self.after_return:
            self.consume_pair()
        self.watching = False


class Returned(Delayed):
    after_return = True


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    for cls in (Delayed, Returned):
        starts = 0
        for r in run_pair(cls, data, packets, "combined", CASES["combined"]):
            v.require(r.checked, "scheduler control")
            starts += 1
        del r
        collect()
        v.require(starts == 2, "paired coverage")
        print("PASS:", cls.__name__, starts, "delayed registration starts")
    print("LIMIT: delayed registration and explicit resume supplied. No camera timing inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
