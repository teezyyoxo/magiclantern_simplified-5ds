# SPDX-License-Identifier: GPL-2.0-or-later
"""V961–970. Execute both services before the queued client completion."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_stage_consumer import STACK_TOP
from test_services import REGS, STACK, STOP
from test_startup_stage_fifth_consumer import declare, transport
from test_startup_stage_fourth_queue import (BASE, BOX, CALL, CLIENT, COMPLETE, CONSUMER, CURRENT,
                                             DEBUG, END, ENV, FSM, LOOP, MATCH, NEXT, Replay, SEQ,
                                             SWITCH, TABLE, TASK, append, arrival, body, bulk, drain,
                                             fourth, gui, initial, preserve_file, setup, stage_three,
                                             stage_two, start, until, words)
from test_usb_replay import bundle, run, v, verify_v33

SLOTS = 0x2d65c
PAIRS = [(4, 0xfe5e3085), (1, 0xfe5e308d), (2, 0xfe5e3131), (3, 0xfe5e3179)]
SERVICES = [(0xfe5e16b0, 0xfe5e172e), (0xfe3f44a0, 0xfe3f44a4),
            (0x246a, 0x247e), (0xfe5e8bb6, 0xfe5e8bc8)]


def prepare(r, inbox, position, value, existing=False):
    frame, deliveries = initial(r, position)
    saved = r.cpu.context_save()
    drain(r, deliveries, position)
    listener = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "index two")
    stage_three(r, inbox, listener, existing)
    declare(r)
    fourth(r, frame, False, value, False, setup)


def enter_client(r, inbox, before, use_gui, caller=STOP+1):
    q = r.load(0x5d50)+14*44
    v.require(r.load(BASE+4) == BOX and r.load(BASE+8) == r.load(0x9400) == FSM
              and r.load(TABLE+4) == 0xfe5e172f and r.load(q+16) == 0x10064
              and r.load(SEQ+32) == before and r.load(CURRENT) == CONSUMER, "pending request")
    if use_gui:
        saved = r.cpu.context_save()
        gui(r)
        r.cpu.context_restore(saved)
        before ^= 0x8000
        v.require(before == r.load(SEQ+32), "GUI reply first")
    # The ready-list helper borrows the generic service stack. Retain the
    # live sequencer frame across that harness call, including its return.
    saved = r.cpu.context_save()
    append(r, TASK, 25)
    r.cpu.context_restore(saved)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK_TOP-24
              and r.load(STACK_TOP-4) == caller, "live sequencer frame")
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
    return before


def deliver(r, before, populated=False):
    r.code.extend(SERVICES)
    previous = [0]*6 if not populated else [0x1001+4*i for i in range(6)]
    r.cpu.mem_write(SLOTS, words(*previous))
    writes, order, hooks = [], [], []

    def observe(cpu, pc, size, data):
        order.append(pc)
        if pc == COMPLETE-1:
            v.require(cpu.reg_read(UC_ARM_REG_LR) == 0xfe5e1751
                      and tuple(cpu.reg_read(k) for k in REGS[:3]) == (0x1000, 0x94bc, 14)
                      and r.load(SEQ+32) == before, "completion arguments")

    def store(cpu, access, addr, size, value, data):
        writes.append((addr, size, value))

    for pc in (0xfe5e16b0, 0x246a, 0xfe5e16e0, 0xfe5e8bb6, COMPLETE-1,
               *(fn-1 for _, fn in PAIRS)):
        hooks.append(r.cpu.hook_add(UC_HOOK_CODE, observe, begin=pc, end=pc))
    for lo, hi in ((FSM+28, FSM+31), (SLOTS, SLOTS+23)):
        hooks.append(r.cpu.hook_add(UC_HOOK_MEM_WRITE, store, begin=lo, end=hi))
    steps = [DEBUG, DEBUG, (0xfe46517a, (None, 1, 0), 0), *([DEBUG]*4), *MATCH]
    v.require(body(r, steps) == FSM, "client machine retained")
    for hook in hooks:
        r.cpu.hook_del(hook)
    expected = [(FSM+28, 4, 0)]*2+[(SLOTS+i*4, 4, fn) for i, fn in PAIRS]
    v.require(order == [0xfe5e16b0, 0x246a, 0xfe5e16e0]+[0xfe5e8bb6]*4+[COMPLETE-1]
              and writes == expected and r.load(FSM+28) == 0 and r.load(BASE+8) == FSM,
              "dispatch state, explicit state and callback order")
    for i, fn in PAIRS:
        previous[i] = fn
    v.require(r.cpu.mem_read(SLOTS, 24) == words(*previous)
              and r.load(SEQ+32) == before ^ 0x1000, "neighbors and single reply")
    return before ^ 0x1000


def park_client(r, inbox, remaining):
    until(r, NEXT, SWITCH)
    v.require(r.load(r.load(0x5d50)+14*44) == TASK, "client receive")
    if remaining:
        v.require(r.load(CURRENT) == bulk.IDLE and r.load(inbox) == CONSUMER, "waiting for others")
    else:
        v.require(r.load(CURRENT) == CONSUMER and not r.load(inbox), "startup selected")
        until(r, SWITCH+1, 0xfe0fce98)
        v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK_TOP-24, "restored sequencer frame")
        v.require(not r.cpu.reg_read(REGS[0]) and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+4) == 5
                  and r.load(inbox+16) == 10, "index five received")


def trial(r, position=0, value=0, use_gui=True, populated=False):
    inbox = start(r)
    prepare(r, inbox, position, value)
    before = enter_client(r, inbox, 0x9000 if value == 0 else 0x209000, use_gui)
    remaining = deliver(r, before, populated)
    park_client(r, inbox, remaining)
    return remaining


def exercise(r):
    transport(r, 2, False, "file")


def sweep(rom):
    for position in (0, 1):
        for value in (None, 255, 0):
            for use_gui in (False, True):
                for populated in (False, True):
                    mask = trial(Replay(rom), position, value, use_gui, populated)
                    print("PASS: services", position, value, use_gui, populated, hex(mask))


if __name__ == "__main__":
    run("v970", exercise, [], "64 service queue checks with FileMgr added first")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
