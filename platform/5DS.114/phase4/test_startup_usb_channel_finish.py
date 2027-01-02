# SPDX-License-Identifier: GPL-2.0-or-later
"""V1321–1330. Follow channel 2 from a block callback to the event task."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

import test_startup_usb_channel_receive as rx
from test_services import REGS, Replay, STOP
from test_startup_stage_service_fifo import queue
from test_startup_usb_channel_receive import CH2, DATA, READ, ROOT, WRITE, irq
from test_usb_replay import bundle, run, v, verify_v33

SERVICE, TASK, PAYLOAD, MAIL, PACKET = (ROOT+i for i in (0x1300, 0x1400, 0x1500, 0x1600, 0x1700))
Q, HANDLE, RING = 0x101084, 0x20008, ROOT+0x1800
DISPATCH = 0xfe3f4420


allocate = rx.channels


def construct(r):
    steps = allocate(r)
    r.cpu.mem_map(0x11000, 4096)
    r.code.extend([(0xfe4df134, 0xfe4df23a), (0xfe32825c, 0xfe328276),
                   (0xfe464370, 0xfe464474), (0xfe4644fe, 0xfe464540)])
    r.code = [(a, b) for a, b in r.code if not a <= 0xfe3f4478 < b]
    r.store(0x46bc, 4)
    queue(r, Q, 100, RING)
    v.require(steps[-7][0] == 0xfe4df182, "constructor boundary")
    return steps[:-7]+[(0xfe464784, (66, 20), SERVICE),
                       (0xfe3f44b8, (None, 0, 0xfea2be98, 21, 18), 202),
                       (0xfe3f4510, (28,), TASK), (0xfe3f4460, (None, 100), HANDLE),
                       (0xfe14b2c8, (100,), 204),
                       (0xfe3f4478, (None, 25, 0, 0xfe4643c3, TASK), 206)]+steps[-6:]


def begin(r, size, status, when="before"):
    with patch.object(rx, "channels", construct):
        t = rx.start(r, size, 0, when)
    v.require(r.load(0x11ebc) == SERVICE and r.load(SERVICE+4) == TASK
              and r.load(TASK+24) == 0xfe4df135 and r.load(TASK+16) == HANDLE, "task setup")
    rounded = rx.request(t, size, 0, size)
    r.cpu.mem_write(DATA, bytes(range(1, rounded+1)))
    r.cpu.mem_write(ROOT+8, bytes([0xa5])*(rounded+4))
    rx.complete(r, rounded, status)
    return t


def finish(t, size, status, pending, bits):
    r = t.r
    pc = 0xfe49e4fd
    calls = []
    if not status:
        t.access(pc, 0xfe49e50a, READ, 24, 0, bits)
        if bits & 0xe0:
            t.access(0xfe49e50b, 0xfe49e51c, WRITE, 24, bits & 0xe0, 0)
        t.access(0xfe49e51d, 0xfe49e526, WRITE, 13, 0, 0)
        pc = 0xfe49e527
        calls.append((0xfe3f4528, (ROOT+8, DATA, size), rx.copy(r)))
    t.access(pc, 0xfe49e6f6, READ, 24, 0, irq.REPLY if pending else 0, *calls)
    posts = [(irq.LOG, (49, 1), 0), (irq.ALLOC, (12,), PACKET)] if pending else []
    irq.until(r, 0xfe49e6f7, irq.NEXT, *posts, (irq.ALLOC, (24,), PAYLOAD),
              (0xfe3f4510, (16,), MAIL))
    expected = bytes([0xa5])*size if status else bytes(range(1, size+1))
    v.require(r.cpu.mem_read(ROOT+8, size+1) == expected+b"\xa5" and r.load(CH2+76) == 1
              and r.load(ROOT+0xcc8) == 1 and not r.load(0xa9c0), "payload and completion flags")
    v.require(r.load(Q+16) == 0x10064 and r.load(RING) == MAIL
              and [r.load(MAIL+i) for i in range(0, 16, 4)] == [SERVICE, 2, PAYLOAD, 24]
              and [r.load(PAYLOAD+i) for i in range(0, 20, 4)] == [ROOT, size, 0, 0, 0],
              "event two queued")
    v.require(r.load(irq.QUEUE+16) == 10+(int(pending) << 16), "independent notice")
    if pending:
        v.require([r.load(PACKET+i) for i in (0, 4, 8)] == [21, 0, 0], "new notice")
    expected_count = 30 if status else 32+bool(bits & 0xe0)
    v.require(len(t.trace) == expected_count, "register count")
    return len(t.trace)


def consume(r):
    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, ROOT+0x2ff0)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], TASK)
    irq.until(r, 0xfe4643c3, DISPATCH, (irq.FREE, (MAIL,), 0))
    v.require([r.cpu.reg_read(k) for k in REGS] == [202, SERVICE, 2, PAYLOAD]
              and r.load(r.cpu.reg_read(UC_ARM_REG_SP)) == 24 and r.load(Q+16) == 100,
              "event task dispatch")
    r.cpu.context_restore(saved)


def trial(r, size, status, pending, bits):
    t = begin(r, size, status)
    count = finish(t, size, status, pending, bits)
    consume(r)
    v.require(count == t.bus.interrupts, "DMA count")
    return count


if __name__ == "__main__":
    run("v1330", irq.exercise, [], "64 vector checks before the event task comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for size in (1, 4, 63, 64):
        for status in (0, 7):
            for pending in (False, True):
                for bits in ((0, 0x20, 0x20e0) if not status else (0,)):
                    count = trial(Replay(rom), size, status, pending, bits)
                    print("PASS: event", size, status, pending, bits, count)
