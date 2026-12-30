# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Deliver paired channel messages from the manager property listener."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_usb_exchange import CANCEL
from test_startup_usb_session import (ARM_TIMER, CASES, CHANGE, COUNT, DATA, DEPTH, DRAIN,
                                       DRIVER, FIRST, FLAG, HEAD, LOCK, MODE, MSG, MUTEX, OBJECT,
                                       OFF, ON, PACKET, REGS, SECOND, SEND_RETURN, TASK,
                                       TIMER, WORK, WORKER, Session, bundle, run_pair, services,
                                       stock, v, verify_v33, words)

ROUTE, CHANNEL, NOTICE = 0x80030016, 0x80030017, 0x80030019
LISTENER = 0xfe416aa4
EXTRA = [(0xfe2b4c74, 0xfe2b4ca8), (0xfe2b5ebc, 0xfe2b5ee4), (0xfe2b5240, 0xfe2b52c4),
         (0xfe2b4a8e, 0xfe2b4b80), (0xfe416f10, 0xfe416f16), (0xfe418b4e, 0xfe418b54)]


class Channels(Session):
    def step(self, cpu, pc, size, data):
        if self.managing:
            if pc == 0xfe416dca:
                payload = cpu.reg_read(REGS[2])
                event = cpu.reg_read(REGS[1])
                # Only events 0, 1 and 2 carry the channel in the second word.
                self.receipts.append((event, self.load(payload+4) if event in (0, 1, 2) else None))
            if pc == 0xfe3f4510 or pc in (0xfe2db998, 0xfe2db9c6, 0xfe3f43e0, 0xfe41e7a4):
                arg = cpu.reg_read(REGS[0])
                result = 0
                if pc == 0xfe3f4510:
                    # The listener can post a second packet before the task runs.
                    v.require(arg == 16 and 1 <= self.n <= 3, "envelope slot")
                    result = PACKET+16*(self.n-1)
                else:
                    self.close_calls.append((pc, arg))
                cpu.reg_write(REGS[0], result)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
        super().step(cpu, pc, size, data)

    def publish(self, key, value, packets):
        self.n = 0
        cpu = self.cpu
        self.store(MSG+4480, value)
        cpu.mem_write(MSG+4512, words(key, 0, MSG+4480))
        self.invoke(self.load(0x4fc0), MSG+4512)
        v.require(self.n == len(packets) == self.load(OBJECT+16) >> 16, "delivery count")
        for i, (message, channel) in enumerate(packets):
            addr, payload = PACKET+16*i, DATA+32*i
            v.require(self.load(addr+4) == message and self.load(addr+8) == payload
                      and self.load(payload) == 0 and self.load(payload+4) == channel, "packet order")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(REGS[0], TASK)
        cpu.reg_write(UC_ARM_REG_SP, MSG+3840)
        self.slice(WORKER, WORK)

    def finish_turn(self, second, depth, pending, answer=None):
        if answer is None:
            self.slice(WORK | 1, DRAIN)
        else:
            self.slice(WORK | 1, CHANGE)
            self.slice(self.answer(answer), DRAIN)
        v.require(self.load(FIRST) == 2 and self.load(SECOND) == second
                  and self.load(DEPTH) == depth and (self.load(OBJECT+16) >> 16) == pending
                  and self.load(MUTEX+8) == 1, "channel effects")
        if pending:
            self.slice(DRAIN | 1, WORK)

    def pair(self, mode):
        if mode != 1:
            return
        self.init_manager()
        self.code.extend(EXTRA)
        self.receipts, self.close_calls = [], []
        self.slice(0xfe416f11, 0xfe416f16)
        v.require(self.load(0x4fc0) == LISTENER+1, "listener registration")
        self.inputs = iter(services((2,)))
        self.start_count = self.load(COUNT)
        self.publish(ROUTE, 1, [(4, 0)])
        self.slice(WORK | 1, CHANGE)
        self.slice(self.answer(ON), SEND_RETURN)
        self.dispatch(24, DRAIN)
        self.check_selection()
        self.publish(CHANNEL, 1, [(1, 1), (1, 0)])
        self.finish_turn(1, 1, 1)
        self.finish_turn(1, 0, 0, OFF)
        self.publish(NOTICE, 0x10, [(0, 1)])
        self.finish_turn(2, 0, 0)
        self.publish(CHANNEL, 0, [(2, 1), (2, 0)])
        self.finish_turn(0, 0, 1)
        self.finish_turn(0, 0, 1, 0x4101005f)
        self.finish_turn(0, 1, 0, ON)
        # Explicitly fire the registered callback at its nominal delay.
        self.now += 15000
        self.enqueue(8)
        self.finish_turn(0, 0, 0, OFF)
        self.publish(ROUTE, 0, [(5, 0)])
        self.slice(WORK | 1, SEND_RETURN)
        v.require(not self.load(FIRST) and not self.load(MUTEX+8) and self.load(MODE) == 2
                  and not self.load(FLAG), "mode still set while 25 is pending")
        self.dispatch(25, DRAIN)
        self.check_channels()
        self.linking = self.firing = self.active = self.managing = False

    def check_channels(self):
        v.require(self.receipts == [(4, None), (1, 1), (1, 0), (0, 1), (2, 1), (2, 0),
                                    (2, 0), (8, None), (5, None)]
                  and self.sleeps == [100] and self.commands == [ON, OFF, ON, ON, OFF]
                  and self.waits == [0]*5 and len(self.acks) == 5, "listener decisions")
        slots = [0, 0, 1, 0, 0, 1, 2, 0, 0]
        v.require(self.releases == [p for i in slots for p in (PACKET+16*i, DATA+32*i)]
                  and self.load(OBJECT+16) == 10 and self.frees == [24, 25]
                  and self.load(LOCK+8) == self.load(MUTEX+8) == 1, "released objects")
        v.require(self.callbacks == [(ARM_TIMER, 2), (CANCEL, 2)]
                  and self.close_calls == [(0xfe2db998, 0), (0xfe2db9c6, 0),
                                           (0xfe3f43e0, 0x990008), (0xfe41e7a4, 0)]
                  and not any(self.load(p) for p in (FIRST, SECOND, MODE, DRIVER, DRIVER+56,
                                                     DEPTH, FLAG, HEAD))
                  and self.load(COUNT) == self.start_count and self.load(TIMER) == 0xffffffff,
                  "channel cleanup")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name, times in CASES.items():
        for r in run_pair(Channels, data, packets, name, times):
            runs += 1
        print("PASS:", name, "2 starts, final activity", r.load(COUNT))
        del r
        collect()
    v.require(runs == 4, "coverage")
    print("PASS: 4 starts, 20 property inputs, 36 deliveries, 4 repeated acquisitions and 4 cleanups")
    print("LIMIT: controlled property sequence and replies. No physical source or automatic recovery assumed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
