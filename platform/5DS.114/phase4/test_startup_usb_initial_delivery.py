# SPDX-License-Identifier: GPL-2.0-or-later
"""V1171–1180. Drain the registration ring up to sleep or the first open."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_stage_fifth_recovery import queue
from test_startup_usb_callback_setup import DEFAULTS, HANDLE, PACKET, Q, TABLE, register, slots
from test_startup_usb_client_gate import CLIENT as ENTRY, DECODE, LOOP, RECEIVE_CLIENT, RECORD, TRACE
from test_startup_usb_client_start import REPORT
from test_startup_usb_client_switch import exercise
from test_startup_usb_handoff_decode import until
from test_startup_usb_priority_block import BLOCK, SWITCH
from test_startup_usb_priority_close import release
from test_startup_usb_priority_ties import CLIENT, CURRENT, IDLE, MANAGER, append, order
from test_startup_usb_resume_sources import CALLBACKS, OPEN
from test_startup_usb_selector_switch import FRESH, constructor
from test_usb_replay import bundle, run, v, verify_v33

FIRST, SECOND, GET, SAVED = 0xfe5721d8, 0xfe5721dc, 0xfe5721e4, 0xfe5721ea


def schedule(r):
    # Supply a ready client and an empty manager queue on a separate stack.
    r.store(CURRENT, MANAGER)
    append(r, CLIENT)
    append(r, IDLE, 31)
    order(r, MANAGER, CLIENT)
    r.store(0x46bc, 3)
    queue(r, Q+44, 4, 0x105500)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (HANDLE+2, 0x105600, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BLOCK, SWITCH)
    v.require(r.load(CURRENT) == CLIENT and r.load(Q+44) == MANAGER, "manager parked")
    order(r, CLIENT)
    r.code.extend([(ENTRY, 0xfe572476), (RECEIVE_CLIENT, 0xfe572f7e), (OPEN, ENTRY),
                   (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                   (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                   (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    until(r, ENTRY+1, LOOP)


def opening(r, when):
    until(r, DECODE+1, FIRST, *constructor(r)[:4])
    for pc, end in ((FIRST, SECOND), (SECOND, GET), (GET, SAVED)):
        if when == pc:
            r.store(TABLE, 2)  # Deliberate timing control, no manager execution.
        until(r, pc+1, end)
    expected = (CALLBACKS if when == FIRST else
                DEFAULTS[:2]+CALLBACKS[2:] if when == SECOND else DEFAULTS)
    v.require(slots(r) == expected and not r.load(RECORD+32), "pre-publication slots")
    handle = r.load(FRESH+64)
    v.require(handle == (42 if when else 0), "handle lookup")
    if not handle:
        until(r, SAVED+1, REPORT)
        v.require(r.cpu.reg_read(REGS[2]) == 0x52c, "missing handle diagnostic")
    return int(expected[0] == CALLBACKS[0])+int(expected[2] == CALLBACKS[2]), handle


def trial(r, accepted, states, when):
    register(r, accepted, states)
    schedule(r)
    for i, value in enumerate(states):
        packet = PACKET+64*i
        before = bytes(r.cpu.mem_read(packet, 36))
        until(r, LOOP+1, DECODE, TRACE, *release(r, packet))
        sp = r.cpu.reg_read(UC_ARM_REG_SP)
        v.require(r.cpu.mem_read(sp+96, 36) == before and r.load(sp+96) == (2 if value else 3)
                  and r.cpu.mem_read(packet, 36) == bytes([0xa5])*36
                  and r.load(Q+16) == 16+((1-i)<<16), "client copy after release")
        if value:
            return i+1, *opening(r, when)
        until(r, DECODE+1, LOOP)
    until(r, LOOP+1, SWITCH, TRACE)
    v.require(r.load(CURRENT) == IDLE and r.load(Q) == CLIENT and slots(r) == DEFAULTS
              and not r.load(RECORD+32), "client waiting without an object")
    return 2, 0, 0


if __name__ == "__main__":
    run("v1180", exercise, [], "64 cold queue comparisons before selector timing controls")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for accepted in (True, False):
        for states in product((0, 1), repeat=2):
            for when in ((0, FIRST, SECOND, GET) if accepted and any(states) else (0,)):
                result = trial(Replay(rom), accepted, states, when)
                print("PASS: delivery", accepted, *states, hex(when), *result)
