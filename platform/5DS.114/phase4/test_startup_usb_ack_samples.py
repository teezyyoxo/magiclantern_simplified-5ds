# SPDX-License-Identifier: GPL-2.0-or-later
"""V1271–1280. Carry a reply acknowledgement through the FPGA worker."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_LR

import test_services as services
import test_startup_usb_bus_worker as dma
import test_startup_usb_registered_irq as irq
from test_services import REGS, Replay
from test_startup_usb_handoff_callback import READ
from test_startup_usb_handoff_receive import idle
from test_startup_usb_handoff_queued import GET, SET, WORD
from test_startup_usb_reply_sampling import pair
from test_usb_replay import bundle, run, v, verify_v33

RETURN = 0xfe49d46c
BASE = 0x36a000


class Transfers:
    def __init__(self, r):
        # Keep worker, client, DMA and interrupt stacks separate.
        self.r = r
        self.trace = []
        old = r.code[:]
        provider = bytes(r.cpu.mem_read(dma.DRIVER, 112))
        r.cpu.mem_map(BASE, 16384)
        self.bus = dma.Bus(r)
        self.code = r.code[:]
        r.cpu.mem_write(dma.DRIVER, provider)
        r.code = old

    def access(self, pc, stop, op, reg, value, result, *prior):
        r = self.r
        old = r.code[:]
        r.code.append((irq.ACCESS, irq.ACCESS+4))
        irq.until(r, pc, irq.ACCESS, *prior)
        v.require([r.cpu.reg_read(k) for k in REGS[:3]] == [op, reg, value], "access arguments")
        target = r.cpu.reg_read(UC_ARM_REG_LR)-1
        handle = 80+len(self.trace)
        r.code = self.code[:]
        index = reg+(0x80 if reg < 13 else 0x81)  # Physical port 0x8d is skipped.
        irq.until(r, irq.ACCESS+1, dma.INNER, *dma.issue(r, handle, op, index, value))
        with patch.object(dma, "STACK", BASE+12288), patch.object(services, "STACK", BASE+16368):
            self.bus.service(handle, (op, index, value, result), None)
        irq.until(r, dma.INNER+1, dma.INNER+4, (dma.TAKE, (handle, 5000), 0))
        irq.until(r, dma.INNER+5, target, (dma.DELETE, (handle,), 0))
        r.code = old
        if op == READ:
            v.require(r.cpu.reg_read(REGS[0]) == result, "returned data")
        self.trace.append((reg, op, value, result))
        if stop != target:
            irq.until(r, target+1, stop)

    def begin(self, ptr):
        irq.until(self.r, irq.NEXT+1, irq.RECHECK, (irq.FREE, (ptr,), 0))

    def reply(self, kind, low=0, high=0):
        self.access(irq.RECHECK+1, irq.HANDLE, READ, 24, 0, irq.REPLY)
        self.access(irq.HANDLE+1, 0xfe49d176, READ, 24, 0, irq.REPLY,
                    (irq.LOG, (49, 1), 0), (irq.OWNER, (), irq.PIN))
        for entry, end, reg, word in ((0xfe49d176, 0xfe49d180, 25, kind),
                                      (0xfe49d180, 0xfe49d18c, 26, 0),
                                      (0xfe49d18c, 0xfe49d198, 27, low),
                                      (0xfe49d198, 0xfe49d1a4, 28, high)):
            self.access(entry+1, end, READ, reg, 0, word)
        self.access(0xfe49d1a5, irq.SELECT, irq.WRITE, 24, irq.REPLY, 0)

    def tail(self, pc, *calls):
        self.access(pc, irq.NEXT, READ, 29, 0, 0, *calls)


def trial(r, first, second, when):
    _, packets = pair(r, first, when)
    transfer = Transfers(r)
    r.code.append((SET, GET+6))
    r.store(WORD, 0)
    expected = 0
    for i, kind in enumerate((first, second)):
        transfer.begin(packets[i])
        if kind:
            transfer.reply(kind, 0x10+i, 0x20+i)
            if kind == 12:
                expected = ((0x20+i) << 16) | (0x10+i)
            transfer.tail(irq.SELECT+1)
        else:
            transfer.access(irq.RECHECK+1, RETURN, READ, 24, 0, 0)
            transfer.tail(RETURN+1)
        v.require(r.load(WORD) == expected and r.load(irq.DONE+8) == 1
                  and r.load(irq.Q) == irq.CLIENT, "status sample and retained credit")
    indices = [24, 24, 25, 26, 27, 28, 24, 29]
    expected_reads = indices+(indices if second else [24, 29])
    v.require([t[0] for t in transfer.trace] == expected_reads
              and transfer.bus.interrupts == len(expected_reads), "transfer order")
    idle(r)
    return expected, len(expected_reads)


if __name__ == "__main__":
    run("v1280", irq.exercise, [], "64 board limit controls before the FPGA reply reads")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for first in (2, 12):
        for second in (0, 2, 12):
            for when in ("before", "after"):
                print("PASS: ack", first, second, when, *trial(Replay(rom), first, second, when))
