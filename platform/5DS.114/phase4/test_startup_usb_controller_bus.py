# SPDX-License-Identifier: GPL-2.0-or-later
"""V321–330. Carry the scan through the controller worker and interrupt timer."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK, STOP
from test_startup_fpga import CODE, IRQ, POLL, PORT, WAIT
from test_startup_usb_bus_worker import SCAN
from test_startup_usb_controller_waits import (BLOCK, BUS, CLIENT, CURRENT, DECODED, DELETE,
                                              DONE, GET, HEAD, IDLE, INNER, LOG, POST, PRIVATE,
                                              PROGRAM, READ, REARM, SET, SPACE, SWITCH, TOKEN,
                                              UC_ARM_REG_LR, WORKER, block, idle_call, operations,
                                              origin, scanning, service, stamp, until)
from test_startup_usb_gate_queue import Q
from test_startup_usb_controller_waits import (COMPLETE, INSTALL, ISR, LOGGED, RECORD, REPORT,
                                              finish, wake)
from test_startup_usb_gate_release import READY
from test_startup_usb_gate_timer import UC_ARM_REG_SP
from test_startup_usb_priority_block import BLOCK as RECEIVE, HANDLE
from test_usb_replay import bundle, run, v, verify_v33

DMA, LINE, EVENT = IDLE+512, PRIVATE+24, 76
MAIL, DEST, RING = Q+88, 0x105700, 0x105740
LIMIT = 10040


def supply(r, value):
    def put(queue, dest):
        r.store(dest, value)
        return 0
    return put


def setup(r):
    client = scanning(r)
    r.code.extend(CODE)
    for page in (PORT, 0xd2090000):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(0xd209066c, 1)
    r.store(0x46b4, 38)
    r.store(0x46bc, 4)
    for ptr, size in ((DMA, 512), (LINE, 24), (MAIL, 44)):
        r.cpu.mem_write(ptr, bytes(size))
    r.store(LINE+12, 1)
    for offset, value in ((16, 1), (20, RING), (36, 0x10000)):
        r.store(MAIL+offset, value)
    for offset, value in ((4, EVENT), (16, 0), (36, 54), (40, 55), (0xa4, 0)):
        r.store(BUS+offset, value)
    delay = r.load(0xfeeaa720+BUS-0x4000+0xa8)
    v.require(delay == 1000, "initial controller timeout")
    r.store(BUS+0xc0, delay)
    r.store(PORT+52, 0)
    r.store(DMA+8, 21)
    r.store(DMA+48, DMA)
    r.cpu.mem_write(DMA+60, bytes([128, 1]))
    return client


def start(r, now, engine):
    r.store(CURRENT+4, 1)
    if engine is None:
        idle_call(r, READY, 0, DMA, 0, 0)
    else:
        r.code.append((POST, POST+4))
        idle_call(r, POST, HANDLE+4, 1)
        r.code.remove((POST, POST+4))
    r.store(CURRENT+4, 0)
    service(r, now, DMA, min(now+5000, LIMIT))
    if engine is None:
        r.cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
        pc = 0xfe3df7c7
    else:
        r.cpu.context_restore(engine)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), STOP)
        v.require(r.load(DEST) == 1, "dispatcher wake")
        pc = SCAN+1
    until(r, pc, WAIT, (SPACE, (52, None), supply(r, 1)), (SET, (51, 4), 0),
          (SPACE, (54, None), supply(r, 0)), (SPACE, (55, None), supply(r, 0)),
          (0xfe3f43d0, (51, 63, 0), 0), (0xfe52a4cc, (135,), 0),
          *((POLL, (51, mask, None), int(mask != 4)) for mask in (8, 16, 32, 4)),
          (GET, (52, None), supply(r, BLOCK)))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:2]) == (EVENT, 1000)
              and r.load(PORT+20) == 3, "interrupt wait")
    arm = [(PROGRAM, stamp(now+1000), 0)] if now+1000 < LIMIT else []
    until(r, WAIT+1, SWITCH, origin(r, now), *arm)
    first = DMA if arm else CLIENT
    v.require(r.load(HEAD) == first+40 and r.load(LINE) == DMA and r.load(PRIVATE) == WORKER
              and r.load(DONE) == CLIENT and r.load(CURRENT) == IDLE, "three waits")
    return r.cpu.context_save()


def callback(r, dma, frame, now, latency):
    # None means the controller interrupt never arrived for this transfer.
    expired = latency is None
    end = now+(1000 if expired else latency)
    v.require(end < LIMIT or end == LIMIT and expired, "limit requires a shared expiry")
    private_due = now+5000
    if not expired:
        r.store(CURRENT+4, 1)
        r.store(PORT+16, 1)
        idle_call(r, IRQ)
        r.store(CURRENT+4, 0)
    alarm = private_due if end == LIMIT else min(private_due if expired else now+1000, LIMIT)
    service(r, end, DMA, alarm)
    r.cpu.context_restore(dma)
    arm = [(REARM, stamp(min(private_due, LIMIT)), 0)] if not expired and now+1000 < LIMIT else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), WAIT+4, *arm)
    v.require(r.cpu.reg_read(REGS[0]) == (9 if expired else 0), "hardware wait result")
    diagnostics = [(0xfe46ebce, (), 0), (0xfe465410, (), 0), (0xfe465410, (), 0),
                   (LOG, (0, 6), 0)] if expired else []
    until(r, WAIT+5, SCAN, *diagnostics, (0xfe3ddc00, (), 0), (POST, (53, BLOCK), 0),
          (GET, (52, None), 1), (0xfe3f43c8, (51, 4), 0),
          *((POLL, (51, mask, None), 1) for mask in (1, 4, 2)), (0xfe52a552, (135,), 0))
    v.require(not r.load(PRIVATE) and not r.load(PRIVATE+8) and not r.load(LINE+8)
              and not r.load(PORT+20) and r.load(CURRENT) == DMA, "callback ran")
    # Use a separate scheduler mailbox to park the higher priority task between scans.
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, value in zip(REGS, (HANDLE+4, DEST, 0)):
        r.cpu.reg_write(reg, value)
    until(r, RECEIVE, SWITCH)
    engine = r.cpu.context_save()
    if end == LIMIT:
        v.require(r.load(CURRENT) == CLIENT and not r.load(DONE), "outer timeout")
        return engine
    v.require(r.load(CURRENT) == WORKER and r.load(DONE) == CLIENT, "driver return")
    r.cpu.context_restore(frame)
    arm = [(REARM, stamp(LIMIT), 0)] if private_due < LIMIT else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), INNER+4, *arm)
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(HEAD) == CLIENT+40,
              "private wait succeeded")
    return engine


def schedule(r, profile):
    v.require(len(profile) == 34 and all(t is None or 0 <= t < 1000 for t in profile),
              "expected 34 interrupt inputs")
    client = setup(r)
    now, engine = 40, None
    for i, (pre, op) in enumerate(operations()):
        calls = [(DELETE, (TOKEN,), 0)] if i else []
        frame = block(r, INNER+5 if i else DECODED+1, calls+pre, op, now, CLIENT)
        dma = start(r, now, engine)
        kind, index, value = op
        v.require(r.load(PORT+12) == (18 if kind == READ else 17)
                  and r.load(PORT+32) == (index << 24 | value << 8 | 1), "register request")
        latency = profile[i]
        engine = callback(r, dma, frame, now, latency)
        now += 1000 if latency is None else latency
        if now == LIMIT:
            r.cpu.context_restore(client)
            until(r, r.cpu.reg_read(UC_ARM_REG_LR), REPORT)
            v.require(r.cpu.reg_read(REGS[2]) == 0x166 and not r.load(RECORD+36)
                      and r.load(HEAD) == WORKER+40, "diagnostic before driver resumes")
            return i+1
    until(r, INNER+5, COMPLETE, (DELETE, (TOKEN,), 0), LOGGED,
          (INSTALL, (None, 170, ISR+1, 0), 0))
    wake(r)
    finish(r, client)
    return 0


def exercise(r):
    v.require(schedule(r, [None]*10+[0]*24) == 10, "ten controller expiries")


def sweep(rom):
    cases = {
        "immediate": ([0]*34, 0),
        "near limit": ([294]*34, 0),
        "nine leading": ([None]*9+[0]*25, 0),
        "nine trailing": ([0]*25+[None]*9, 0),
        "ten leading": ([None]*10+[0]*24, 10),
        "ten trailing": ([0]*24+[None]*10, 34),
        "spaced": (([None, 0, 0]*10)+[0]*4, 28),
        "returned on last millisecond": ([999]*10+[0]*24, 0),
        "mixed fit": ([None]*9+[999]+[0]*24, 0),
        "mixed expiry": ([250]*4+[None]*9+[0]*21, 13),
    }
    for label, (profile, expected) in cases.items():
        actual = schedule(Replay(rom), profile)
        v.require(actual == expected, label)
        print("PASS:", label, "diagnostic at access" if actual else "enabled", actual or 34)


if __name__ == "__main__":
    run("v330", exercise, [], "640 controller expiries with callback delivery and 64 client diagnostics")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
