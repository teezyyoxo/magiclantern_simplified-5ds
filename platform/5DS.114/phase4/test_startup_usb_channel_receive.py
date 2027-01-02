# SPDX-License-Identifier: GPL-2.0-or-later
"""V1311–1320. Follow channel 2 through its register polls and block completion."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_SP

import test_startup_usb_ack_handoff as ack
import test_startup_usb_setup_blocks as block
from test_services import REGS, Replay
from test_startup_usb_ack_handoff import CH2, READ, ROOT, Transfers, copy, irq
from test_startup_usb_ack_handoff import channels as build_channels
from test_startup_usb_setup_poll import POLL_CODE
from test_usb_replay import bundle, run, v, verify_v33

DATA, DESCRIPTOR = 0x390000, 0x398000
LOG = (irq.LOG, (49, 1), 0)
WRITE = irq.WRITE


def channels(r):
    steps = build_channels(r)
    r.cpu.mem_map(DATA, 0x9000)
    return [(pc, args, DATA if pc == 0xfe3f43f0 else value) for pc, args, value in steps]


def start(r, size, mode, when):
    buses = []

    def capture(machine):
        buses.append(Transfers(machine))
        return buses[0]

    with patch.object(ack, "channels", channels), patch.object(ack, "Transfers", capture):
        result = ack.trial(r, 8, 8, size, when, mode)
    v.require(result == (size, 20, "receive") and len(buses) == 1
              and r.load(0xa9bc) == DATA and r.load(CH2+72) == 1024, "channel receive entry")
    r.code.extend([*POLL_CODE, (0xfe49e1a0, 0xfe49e304), (0xfe49e4d4, 0xfe49e718)])
    r.store(r.load(0x5304), 1 << 16)
    r.store(block.BUS+44, 56)
    r.store(block.BUS+52, 0)
    return buses[0]


def request(t, size, misses, sample):
    r = t.r
    t.access(0xfe49e675, 0xfe49e1cc, READ, 14, 0, 0 if misses else sample, LOG, LOG, LOG)
    for i in range(misses):
        t.access(0xfe49e1cd, 0xfe49e1dc, WRITE, 13, 0x103, 0)
        t.access(0xfe49e1dd, 0xfe49e1cc, READ, 14, 0, sample if i+1 == misses else 0)
    writes = ((2, 0, 0xfe49e2a0), (9, 0x800, 0xfe49e2aa), (8, 0x20e1, 0xfe49e2b4),
              (10, 8, 0xfe49e2be), (11, 0, 0xfe49e2c8))
    pc = 0xfe49e1cc
    for index, value, stop in writes:
        t.access(pc+1, stop, WRITE, index, value, 0)
        if index == 2:
            v.require(r.load(0xa9c4) == misses+1, "length read count")
        pc = stop
    t.access(pc+1, 0xfe49e140, READ, 29, 0, 8)
    t.access(0xfe49e141, 0xfe49e2f0, WRITE, 13, 0x103, 0, LOG)
    t.access(0xfe49e2f1, 0xfe49e140, READ, 13, 0, 0x9000)
    irq.until(r, 0xfe49e141, block.IN, LOG)
    rounded = (size+3) & ~3
    v.require([r.cpu.reg_read(k) for k in REGS] == [DATA, rounded, 1, 0]
              and r.load(CH2+52) == ROOT+8 and r.load(CH2+56) == size, "mode zero transfer")
    return rounded


def supply(r, word):
    def put(queue, dest):
        r.store(dest, word)
        return 0
    return put


def complete(r, rounded, status):
    previous = r.code
    r.code = [(0xfe3dee64, 0xfe3defa0), (block.CALLBACK, block.CALLBACK+8)]
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    irq.until(r, block.IN+1, block.TAKE,
              (block.CREATE, (None, 0), 150), (block.WAKE, (), 0),
              (block.GET, (56, None), supply(r, DESCRIPTOR)), (block.SPACE, (56, None), supply(r, 3)),
              (block.COPY, (DESCRIPTOR, None, 28), copy(r)), (block.POST, (54, DESCRIPTOR), 0),
              (block.SET, (51, 1), 0))
    context = r.load(DESCRIPTOR+24)
    v.require([r.load(DESCRIPTOR+i) for i in range(0, 24, 4)] ==
              [0xfe3de2a9, DATA, rounded, 1, 0, block.CALLBACK+1]
              and context == sp-32 and r.load(context+4) == 150, "block descriptor")
    if status is None:
        irq.until(r, block.TAKE+1, block.REPORT, (block.TAKE, (150, 60000), 9))
        v.require(r.cpu.reg_read(REGS[2]) == 0x70a, "wait diagnostic")
        r.code = previous
        return
    saved = r.cpu.context_save()
    Replay.call(r, r.load(DESCRIPTOR+20), (status, context), None, (block.GIVE, (150,), 0))
    r.cpu.context_restore(saved)
    irq.until(r, block.TAKE+1, 0xfe49e4fc, (block.TAKE, (150, 60000), 0),
              (block.DELETE, (150,), 0))
    v.require(r.load(context) == status and r.cpu.reg_read(REGS[0]) == status and r.cpu.reg_read(UC_ARM_REG_SP) == sp,
              "block return")
    r.code = previous


def trial(r, size, mode, misses, status):
    t = start(r, size, mode, "before" if misses else "after")
    rounded = request(t, size, misses, size if not misses else 1)
    complete(r, rounded, status)
    v.require(t.bus.interrupts == len(t.trace) == 29+2*misses, "register transactions")
    return rounded, len(t.trace)


if __name__ == "__main__":
    run("v1320", irq.exercise, [], "64 vector controls before channel block comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for mode, size in ((0, 1), (0, 4), (0, 63), (0, 64), (1, 511), (1, 512), (2, 1023)):
        for misses in (0, 1, 4):
            for status in (0, 7, None):
                result = trial(Replay(rom), size, mode, misses, status)
                print("PASS: receive", mode, size, misses, status, *result)
