# SPDX-License-Identifier: GPL-2.0-or-later
"""V950. Deliver the 24-byte index-four client request to the original row-zero handler."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_stage_consumer import STACK_TOP
from test_services import REGS, STACK, STOP
from test_startup_stage_fourth_consumer import (ALLOC, CALL, COMPLETE, CONSUMER, CURRENT, END,
                                                MATCH, Replay, SEQ, SWITCH, arrival, body, bulk,
                                                drain, fourth, initial, preserve_file, stage_three,
                                                stage_two, start, until, words)
from test_startup_stage_fourth_recovery import (BUILDER, CLIENT, RESUME, STAGES, check_usb, clients,
                                                gui, overlap, page, queue, stalled)
from test_startup_stage_service_fifo import LOOP, NEXT, append
from test_usb_replay import bundle, v, verify_v33

BASE, BOX, TASK, FSM, ENV, RING = (0x358000+256*i for i in range(6))
LOG, ENTRY, TABLE = 0xfe46512c, 0xfe5e201b, 0xfea291f8
DEBUG = (LOG, (None, 2), 0)


def setup(r, original):
    steps = clients(r, original)
    page(r, BASE)
    r.code.extend([(0xfe5e201a, 0xfe5e20b6), (0xfe5e2494, 0xfe5e252a),
                   (0xfe5e26a4, 0xfe5e26d8), (0xfe5d2af4, 0xfe5d2b0e),
                   (0xfe3f43a8, 0xfe3f43ac), (0x2574, 0x25c6), (0x3122, 0x31a0),
                   (0xfe5e172e, 0xfe5e1756)])
    r.store(0x93fc, 0)
    r.store(BOX, r.load(0x35b8))
    r.store(BOX+8, 1)
    r.store(BOX+16, 0x2001e)
    r.store(BOX+20, ENTRY)
    queue(r, r.load(0x5d50)+14*44, 100, RING)
    r.cpu.mem_write(FSM, words(r.load(0x35b4), 0, 0, 0x2357, TABLE, 19, 1, 0))
    calls = [(LOG, (None, 1), 0), DEBUG, (ALLOC, (88,), BASE), DEBUG,
             (0xfe3f4428, (None, 25, 8192, 100, ENTRY), BOX),
             (0xfe3f44b8, (None, 0, TABLE, 19, 1), FSM)]
    calls.extend((0xfe3f44d0, (None, 0), 0x220+i*2) for i in range(5))
    calls.extend([DEBUG, (0xfe3f43d8, (None, 0), 0x230)])
    i = steps.index((0xfe5e2506, (25,), 0))
    steps[i:i+1] = calls
    i = steps.index((0xfe5e26a8, (0, CLIENT, 24), 0))
    steps[i] = (0x10ea, (16,), ENV)
    return steps


def trial(r, value=0, position=0, stage=None):
    wake = []
    if stage is None:
        inbox = start(r)
    else:
        inbox, _ = overlap(r, stage, "both")
        for pc in (BUILDER, RESUME):
            r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, address, *_: wake.append(address),
                           begin=pc, end=pc)
    frame, deliveries = initial(r, position)
    saved = r.cpu.context_save()
    drain(r, deliveries, position)
    listener = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "index two")
    stage_three(r, inbox, listener, stage is not None)
    fourth(r, frame, False, value, False, setup)
    before = 0x9000 if value == 0 else 0x209000
    q = r.load(0x5d50)+14*44
    v.require(r.load(BASE+4) == BOX and r.load(BASE+8) == r.load(0x9400) == FSM
              and r.load(TABLE+4) == 0xfe5e172f and r.load(q+16) == 0x10064
              and r.load(SEQ+32) == before and r.load(CURRENT) == CONSUMER, "pending request")
    if stage is not None:
        saved = r.cpu.context_save()
        gui(r)
        r.cpu.context_restore(saved)
        before ^= 0x8000
        v.require(before == r.load(SEQ+32) == 0x1000, "client is last")
    # The ready-list helper borrows the generic service stack. Retain the
    # live sequencer frame across that harness call, including its return.
    saved = r.cpu.context_save()
    append(r, TASK, 25)
    r.cpu.context_restore(saved)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK_TOP-24
              and r.load(STACK_TOP-4) == STOP+1, "live sequencer frame")
    until(r, END+1, SWITCH)
    v.require(r.load(CURRENT) == TASK and r.load(inbox) == CONSUMER, "worker turn")
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    lr = r.cpu.reg_read(UC_ARM_REG_LR)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(CONSUMER+80) == sp-64 and r.load(sp-12) == lr, "saved startup frame")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], BOX)
    until(r, LOOP, CALL, (0x1284, (ENV,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (BASE, 0, CLIENT, 24)
              and r.load(q+16) == 100, "same request")
    seen = []

    def observe(cpu, pc, size, data):
        seen.append((cpu.reg_read(UC_ARM_REG_LR), *(cpu.reg_read(reg) for reg in REGS[:3])))

    hook = r.cpu.hook_add(UC_HOOK_CODE, observe, begin=COMPLETE-1, end=COMPLETE-1)
    result = body(r, [DEBUG, (0xfe5e16b0, (0,), 0), (0xfe5e16e0, (), 0), *MATCH])
    r.cpu.hook_del(hook)
    v.require(result == FSM and seen == [(0xfe5e1751, 0x1000, 0x94bc, 14)]
              and r.load(SEQ+32) == before ^ 0x1000, "stored completion callback")
    until(r, NEXT, SWITCH)
    v.require(r.load(q) == TASK, "empty receive")
    if stage is None:
        v.require(r.load(CURRENT) == bulk.IDLE and r.load(inbox) == CONSUMER, "both tasks blocked")
    else:
        v.require(r.load(CURRENT) == CONSUMER and not r.load(inbox), "client woke startup")
        until(r, SWITCH+1, 0xfe0fce98)
        v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK_TOP-24, "restored sequencer frame")
        v.require(not r.cpu.reg_read(REGS[0]) and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+4) == 5
                  and r.load(inbox+16) == 10 and not wake, "received index five without USB wake")
        check_usb(r)
        stalled(r, 0)
    return r.load(SEQ+32)


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for pos in (0, 1):
        for val in (None, 255, 0):
            print("PASS: queued client", pos, val, hex(trial(Replay(rom), val, pos)))
    for point in STAGES:
        print("PASS: queued client USB", point, hex(trial(Replay(rom), 0, 1, point)))
