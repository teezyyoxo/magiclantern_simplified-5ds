# SPDX-License-Identifier: GPL-2.0-or-later
"""V1261–1270. Trace teardown, the first owner clear and a fresh initialization."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_stage_fifth_recovery import queue
from test_startup_usb_callback_setup import (ALT, BUFFER, CALLBACK, CLIENT, DRIVER, HANDLE, LOG, OWNER,
                                             PACKET, Q, TABLE, packet, register, task)
from test_startup_usb_client_gate import copy
from test_startup_usb_initial_delivery import DECODE, LOOP, TRACE, release, schedule, until
from test_startup_usb_state_callers import CREATE, ROW, callers, exercise, pointers
from test_startup_usb_status import NATIVE, STATUS, services
from test_usb_replay import bundle, run, v, verify_v33

END, WAIT, MESSAGE = 0xfe572a1a, 0xfe3f43d0, PACKET+128


def begin(r, selector, value):
    register(r)
    r.code.extend([(0x3122, 0x31a0), *NATIVE, (END, 0xfe572a70), (0xfe310e4c, 0xfe310e62),
                   (0xfe49d89a, 0xfe49d8a8), (0xfe3241d6, 0xfe3241e4),
                   (0xfe57296e, 0xfe572994), (0xfe3f3f50, 0xfe3f3f5c),
                   (0xfe572926, 0xfe57296e)])
    # Isolate the selector at teardown from the sampled provider state.
    Replay.call(r, STATUS+1, (), 0, *services((value,)))
    r.store(TABLE, selector)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, r.load(ROW+12), WAIT, (0xfe326180, (82,), MESSAGE),
          (0xfe3f44e8, (MESSAGE, None, 36), copy(r)))
    v.require(r.load(Q+16) == 0x30010 and r.load(BUFFER+8) == MESSAGE and r.load(MESSAGE) == 1
              and [r.cpu.reg_read(p) for p in REGS[:3]] == [83, 2, 20000], "exit packet and wait")
    v.require(r.load(ALT+48) == (0xfe323edf if selector == 1 else CALLBACK)
              and r.load(DRIVER+96) == (0xfe49d899 if selector == 2 else CALLBACK)
              and r.load(OWNER) == 1, "only selected state slot retired")
    return r.cpu.context_save()


def drain(r):
    schedule(r)
    for i, addr in enumerate((PACKET, PACKET+64, MESSAGE)):
        until(r, LOOP+1, DECODE, TRACE, *release(r, addr))
        v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == (3 if i < 2 else 1), "exit order")
        if i < 2:
            until(r, DECODE+1, LOOP)
    until(r, DECODE+1, 0xfe3f4450, TRACE, (0xfe3f44a8, (83, 2), 0))
    v.require(r.load(OWNER) == 1 and r.load(Q+16) == 16, "exit signalled before clear")


def retire(r, caller, result):
    r.cpu.context_restore(caller)
    r.cpu.reg_write(REGS[0], result)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), STOP, *([(0xfe465788, (), 0)] if result else []),
          (0xfe3f43e0, (83,), 0), (0xfe3f4468, (HANDLE,), 0), (0xfe32610a, (82,), 0))
    v.require([r.load(OWNER+i) for i in range(0, 20, 4)] == [0, 0, 84, 0, 0], "owner clear")
    Replay.call(r, END+1, (), 1)


def restart(r, active):
    # Supply the same queue storage and a distinct task number on recreation.
    queue(r, Q, 16, BUFFER)
    steps = [(0xfe2e49c8, (), 0), (0xfe326098, (36, 10), 82),
             (0xfe3f4470, (None, 16), HANDLE), (0xfe3f4368, (None, 0), 83), *task(CLIENT+1, 43)]
    for i, value in enumerate((0, active)):
        steps.extend([(LOG, (50, 1, None, value), 0), *packet(r, PACKET+64*i, 2 if value else 3)])
    Replay.call(r, r.load(ROW+4), (), 0, *steps)
    v.require(r.load(OWNER) == 1 and r.load(OWNER+8) == 86 and r.load(Q+16) == 0x20010
              and r.load(ALT+48) == r.load(DRIVER+96) == CALLBACK and r.load(PACKET) == 3
              and r.load(PACKET+64) == 3-active, "fresh state pair")
    Replay.call(r, CREATE+1, (), 1)
    return r.load(PACKET+64)


def trial(r, selector, value, result):
    caller = begin(r, selector, value)
    if not result:
        drain(r)
    retire(r, caller, result)
    return restart(r, value-1)


if __name__ == "__main__":
    run("v1270", exercise, [], "64 cold registration comparisons before owner lifetime checks")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    v.require(callers(rom, END) == () and pointers(rom, END) == (ROW+12,)
              and callers(rom, 0xfe310e4c) == (0xfe572a2c,), "teardown references")
    for selector in (0, 1, 2):
        for value in (1, 2):
            for result in (0, 9):
                print("PASS: owner", selector, value, result, trial(Replay(rom), selector, value, result))
