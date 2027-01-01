# SPDX-License-Identifier: GPL-2.0-or-later
"""V921–930. Run the drive request and restore the blocked FileMgr receiver."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import STACK, STOP
from test_startup_drives import ALLOC, BRIDGE, LOCK, LOCKED, LOG1, ROOT, ROUTE
from test_startup_stage_file_completion import (DRIVE, FILE_CODE, LOG3, MATCH, NEXT, SET,
                                                body, enter, pick, receive, services)
from test_startup_stage_natural_order import CALL, CURRENT, SWITCH, page, preserve_file
from test_startup_stage_provider_choice import (FILE, FILE_STATE, FM, LOG, REGS, Replay, SEQ, arrival,
                                                bulk, park, post, start, transport, until)
from test_startup_stage_service_fifo import PICK, append, queue
from test_usb_replay import bundle, run, v, verify_v33

SLOT, DEVICE, NODE = 0x354000, 0x354100, 0x354300
RING, BOX, PTR, TASK = SLOT+1024, 0x2001e, 0x33f500, SLOT+2048


def mount(r, deliveries, position):
    peer_bit = r.load(SEQ+32) & 0x100000
    for p in (SLOT, ROOT, 0xa9ec):
        page(r, p)
    q = r.load(0x5d50)+14*44
    r.store(0x46bc, 15)
    queue(r, q, 100, RING)
    r.code.extend([*FILE_CODE, *ROUTE, (0x3122, 0x31a0),
                   (0xfe3f4390, 0xfe3f4394), (0xfe3f4498, 0xfe3f449c)])
    Replay.call(r, DRIVE, (0, 1, 1, 0), None, LOG3)
    v.require(r.load(FM+0xcc) == 1, "presence supplied")

    def zero(dst, size):
        r.cpu.mem_write(dst, bytes(size))
        return dst

    steps = [(0xfe1e30b4, (), 0), (0xfe465566, (None, 0, 0xfe51669d), 0),
             (0xfe465566, (None, 0, 0xfe516699), 0), LOG1, (0xfe3f4460, (None, 100), BOX),
             (0xfe3f44d0, (None, 1), LOCK), (0xfe2e3444, (), 0),
             (ALLOC, (16,), SLOT), LOG1, (ALLOC, (16,), SLOT+16), LOG1,
             (0xfe3f4478, (None, 28, 0x1000, 0xfe28e9b7, 0), 0x184)]
    for i, kind, init in ((0, 1, 0xfe2f32d0), (1, 3, 0xfe2f2062)):
        dev = DEVICE+192*i
        steps.extend([(0xfe2e3504, (i,), kind), (ALLOC, (192,), dev),
                      (0xfe3f4518, (dev, 192), zero), (init, (dev,), 0),
                      LOG1, (ALLOC, (20,), NODE+20*i), LOG1])
    steps.extend([LOG1, (0xfe5ae610, (FM+0x88,), 0), (LOG, (0x21, 1), 0),
                  LOCKED, LOG1, LOG1, LOG1])
    code = r.code
    r.code = [(a, b) for a, b in code if not any(a <= pc < b for pc, _, _ in steps)]
    pick(r, (FILE,), FILE)
    pc = enter(r, FILE)
    for ptr, args in deliveries:
        receive(r, FILE, pc, ptr, args)
        calls = services(r, args, True)
        if args[1:3] == (1, 0x2040001) and position == 2:
            # A present slot is sampled on either side of the late change.
            sample = (0xfe4656ac, (1, 100, 0, 0), DEVICE)
            i = calls.index((0xfe3f4aea, (1, 0), 0))
            calls[i:i+1] = [sample, (0xfe495e0a, (DEVICE, None, None), 0), calls[i], LOG3,
                            sample, (0xfe495e0a, (DEVICE, 1, 0), 0), (LOG, (0x24, 5), 0)]
        if args[1] == 2:
            calls[1:4] = steps
        v.require(body(r, calls) == FILE_STATE, "FileMgr registration")
        pc = NEXT
    r.code = code
    park(r, FILE, bulk.IDLE)
    v.require(r.load(0xa9ec) == DRIVE and r.load(ROOT+8) == BRIDGE and r.load(ROOT) == NODE
              and r.load(NODE+12) == 0xfe2f36e9 and r.load(q+16) == 0x10064
              and r.load(ROOT+32) == 8 and r.load(ROOT+36) == SLOT
              and r.load(FILE_STATE+28) == 1 and r.load(SEQ+32) == peer_bit+0x2000+(position == 2)*128,
              "queued drive command and blocked listener")
    return preserve_file(r), q


def worker(r, frame, q, error):
    seen = []

    def observe(cpu, pc, size, data):
        seen.append(tuple(cpu.reg_read(reg) for reg in REGS))

    hook = r.cpu.hook_add(UC_HOOK_CODE, observe, begin=DRIVE-1, end=DRIVE-1)
    before = r.load(SEQ+32)
    steps = [LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0), LOG1, LOG1, (LOG, (0x23, 3), 0),
             (0xfe2befd8, (0, DEVICE), 0), (0xfe2e3546, (), 0),
             (0xfe2f3340, (DEVICE, 0, 0), int(not error))]
    if error:
        steps.extend([(LOG, (0x23, 6), 0), LOG3, (0xfe3f5066, (1,), 0),
                      (0xfe5ab17c, (0x82104001,), 0)])
        tail = []
    else:
        steps.extend([(0xfe2bf276, (DEVICE, 0), 0), (0xfe48b714, (DEVICE+156, None, 65), 0),
                      (0xfe516c80, (), 0), (0xfe267ebe, (DEVICE, DEVICE+156, 0, 0), 0),
                      (0xfe51640c, (0,), 0), (0xfe2bf1ac, (DEVICE, 0), 0),
                      (0xfe46eb84, (0,), 0), (0xfe46ebaa, (0,), 0), (0xfe46eb9c, (0,), 0),
                      LOG3, LOG3])
        tail = [(0xfe28f686, (0,), 0), (LOG, (0x23, 3), 0)]
    steps.append((0x10ea, (16,), PTR))
    code = r.code
    r.code = [(a, b) for a, b in code if not any(a <= pc < b for pc, _, _ in steps)]
    append(r, TASK, 28)
    Replay.call(r, PICK, (), TASK)
    r.store(CURRENT, TASK)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, 0xfe28e9b7, SWITCH, *steps)
    lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
    v.require(r.load(CURRENT) == FILE and r.load(q+16) == 100 and r.load(SEQ+32) == before,
              "drive worker preempted")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "restored listener")
    until(r, frame[0]+1, CALL, (0x1284, (PTR,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (FM, 6, int(error), 1),
              "drive result packet")
    calls = [LOG3]
    if error:
        calls.append((LOG, (0x24, 5), 0))
    calls.extend([(0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3])
    calls.extend((SET, (prop, None, 4), 0) for prop in
                 (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015))
    calls.extend([*MATCH, (0xfe3fb3f6, (), 0)])
    v.require(body(r, calls) == FILE_STATE and r.load(FILE_STATE+28) == 2
              and r.load(SEQ+32) == before ^ 0x2000 and r.load(FM+0xd0) == 1
              and r.load(FM+0xf0) == int(error), "completion and error status")
    park(r, FILE, TASK)
    next_frame = r.cpu.reg_read(UC_ARM_REG_LR)-1, r.cpu.reg_read(UC_ARM_REG_SP)
    until(r, SWITCH+1, lr-1)
    v.require(r.load(FILE+80) == next_frame[1]-64 and r.load(next_frame[1]-12) == next_frame[0]+1,
              "second FileMgr wait saved")
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "restored drive stack")
    until(r, lr, 0xfe28ea40, *tail)
    until(r, 0xfe28ea41, SWITCH)
    r.cpu.hook_del(hook)
    r.code = code
    v.require(seen == ([(1, 15, 1, 0)] if error else [(0, 15, 1, 0x2000), (0, 8, 1, 0)])
              and r.load(CURRENT) == bulk.IDLE and r.load(q) == TASK, "drive returned to wait")
    return next_frame


def trial(r, position=0, outcome="ok", peer="before"):
    inbox = start(r)
    deliveries = post(r, 15, position)
    if peer == "before":
        arrival(r)
    frame, q = mount(r, deliveries, position)
    if outcome != "held":
        worker(r, frame, q, outcome == "error")
    if peer == "after":
        arrival(r)
    expected = (0x2000 if outcome == "held" else 0) | (0x80 if position == 2 else 0)
    if peer == "missing":
        expected |= 0x100000
    v.require(r.load(SEQ+32) == expected and r.load(inbox+16) >> 16 == int(not expected),
              "independent prerequisite bits")
    return expected


def exercise(r):
    transport(r, 1, True, "file")


def sweep(rom):
    for position in range(3):
        for outcome in ("ok", "error", "held"):
            for peer in ("before", "after", "missing"):
                mask = trial(Replay(rom), position, outcome, peer)
                print("PASS: drive", position, outcome, peer, hex(mask))


if __name__ == "__main__":
    run("v930", exercise, [], "64 file queue controls with an earlier peer completion")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
