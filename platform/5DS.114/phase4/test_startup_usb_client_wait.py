# SPDX-License-Identifier: GPL-2.0-or-later
"""V100 supplement. Can a client wait take the setup completion?"""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_cutover import Notice
from test_startup_usb_exchange import (CASES, DONE, MSG, QUEUE, REGS, RING, TAKE, WORK_SP,
                                       bundle, run_pair, stock, v, verify_v33)
from test_startup_usb_late import SENDER
from test_startup_usb_resume_sources import RECORD, TABLE, TEMPLATE

RECEIVE_CLIENT = 0xfe572f2c
CLIENT = 0xfe5722a6


class Client(Notice):
    dispatching = False

    def step(self, cpu, pc, size, data):
        if self.dispatching:
            if pc == RECEIVE_CLIENT:
                dest = cpu.reg_read(REGS[0])
                cpu.mem_write(dest, bytes(36))
                self.store(dest, self.client_number)
                self.client_received += 1
                cpu.reg_write(REGS[0], 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == TAKE:
                self.client_takes.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1]), self.load(DONE+8)))
        super().step(cpu, pc, size, data)

    def observe_late(self):
        super().observe_late()
        # Deliver a separate client message at its receive boundary.
        # Stop at the first instruction after the selected driver wrapper.
        self.code.extend([(CLIENT, 0xfe572476), (0xfe57289e, 0xfe572916),
                          (0xfe310cde, 0xfe310d0c), (0xfe310fa8, 0xfe310fda),
                          (0xfe49dcce, 0xfe49dd32)])
        saved = self.cpu.context_save()
        self.cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        self.cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.store(RECORD+32, MSG+1536)
        self.store(MSG+1536+80, self.load(TEMPLATE+80))
        self.store(TABLE+16, 1)
        self.store(TABLE+8, 2)
        self.dispatching, self.client_received, self.client_takes = True, 0, []
        self.slice(CLIENT+1, self.client_end)
        self.dispatching = False
        v.require(self.client_received == 1 and self.client_takes == [(self.done, 10000, 1)]
                  and not self.load(DONE+8) and self.load(QUEUE+16) == 0x1000a
                  and self.load(RING+8) == MSG and self.load(MSG) == self.usb_command,
                  "setup completion consumed before driver dispatch")
        v.require(not self.returns and not self.load(self.row)
                  and self.cpu.mem_read(SENDER+73, 1) == bytes([2]), "setup still suspended")
        self.cpu.context_restore(saved)
        self.tokens_left = 0


class Ten(Client):
    client_number, usb_command, client_end = 10, 27, 0xfe5728ae


class Eleven(Client):
    client_number, usb_command, client_end = 11, 26, 0xfe5728d2


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    for cls in (Ten, Eleven):
        for r in run_pair(cls, data, packets, "combined", CASES["combined"]):
            v.require(r.checked and r.load(MSG) == cls.usb_command and r.load(QUEUE+16) == 0x1000a,
                      "command still queued after resume control")
            print("PASS: client", cls.client_number, "took setup signal with command", cls.usb_command, "queued")
        del r
        collect()
    print("LIMIT: supplied client messages, driver state and scheduling. No hardware timing inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
