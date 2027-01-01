# SPDX-License-Identifier: GPL-2.0-or-later
"""V971–980. Carry two 0x1111 notices through the table installed by command zero."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_stage_client_setup import (BASE, CALL, CURRENT, DEBUG, FSM, NEXT, PAIRS,
                                              Replay, SEQ, SLOTS, TASK, arrival, body,
                                              declare, deliver, drain, enter_client, fourth, initial,
                                              park_client, preserve_file, setup, stage_three, stage_two,
                                              start, transport, until, words)
from test_startup_stage_fourth_recovery import Services, page, queue
from test_startup_stage_fourth_queue import LOG
from test_usb_replay import bundle, run, v, verify_v33

ROOT, HANDLE, RECEIVER = 0x959c, 0x20022, 0xfe5e7c7b
POOL, RING, BUFFER, NOTICE, TEMP, ROWS, ENV = (0x35b000+i*4096 for i in range(7))
INFO, TRACE, DETAIL = (LOG, (None, 3), 0), 0xfe46517a, 0xfe4651d0
ALLOC, FREE = 0xfe3f4510, 0xfe3f4520


def install(r, original):
    steps = setup(r, original)
    for addr in (POOL, RING, BUFFER, NOTICE, TEMP, ROWS, ENV):
        page(r, addr)
    r.store(0x46bc, 17)
    queue(r, r.load(0x5d50)+16*44, 16, RING)
    r.store(0x93ac, 0)
    r.store(0x94d8, ROWS)
    r.store(0x9434, 0)
    r.store(0x937c, 0)
    r.cpu.mem_write(SLOTS, bytes([0x55])*40)
    r.code.extend([(0xfe5e81ee, 0xfe5e8454), (0xfe3f3f50, 0xfe3f3f5c),
                   (0xfe5e7c7a, 0xfe5e7db6), (0xfe5e76ec, 0xfe5e78ca),
                   (0xfe5e8c38, 0xfe5e8c4a), (0xfe5e3084, 0xfe5e3130),
                   (0xfe0afbfe, 0xfe0afc42)])
    calls = [(0xfe3f4460, (None, 16), HANDLE), (0xfe3f4478, (None, 25, 4096, RECEIVER, 0), 0x206),
             (TRACE, (None, 3, 0), 0), (LOG, (None, 1), 0)]
    for i, size in enumerate((0x414, 40, 32, 92, 216, 72, 28)):
        dst = {0: POOL, 3: BUFFER}.get(i, POOL+1536+256*i)
        calls.append((0xfe464784, (14, size), dst))
    calls.extend([(0xfe5e7078, (), 0), (LOG, (None, 1), 0), (0xfe417886, (14, 0xfe5e6e71), 0)])
    i = steps.index((0xfe5e81ee, (14, 25, 0), 0))
    steps[i:i+1] = calls
    return steps


def dispatch(r, forward, index):
    address, tmp = NOTICE+128*index, TEMP+16*index
    saved = r.cpu.context_save()
    q = r.load(0x5d50)+16*44
    q10 = r.load(0x5d50)+14*44

    def clear(ptr, size):
        r.cpu.mem_write(ptr, bytes(size))
        return ptr

    # Keep producer and receiver stacks separate from the suspended tasks.
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-32768)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, 0xfe5e840b, STOP, INFO, (ALLOC, (92,), address), (0xfe3f4518, (address, 92), clear))
    v.require(not r.cpu.reg_read(REGS[0]), "producer return")
    v.require(r.load(q+16) == 0x10010 and r.load(address+4) == 0x1111, "notice posted")
    calls = [(0xfe3f44e8, (BUFFER, address, 92), Services(r).copy),
             (0xfe6165a8, (0, 1, 1), 0), (LOG, (None, 1), 0), (ALLOC, (12,), tmp), INFO]
    if forward:
        calls.extend([(0xfe5e7078, (), 0), DEBUG, (0xfe6165a8, (1, 1, 0), 0),
                      (TRACE, (None, 0, 0x10001), 0), (TRACE, (None, 3, 0x10001), 0),
                      (DETAIL, (None, 1, 0x10001, 0x200001), 0),
                      (TRACE, (None, 0, 0), 0), (TRACE, (None, 0, ROWS), 0), (0x10ea, (16,), ENV)])
    calls.extend([(0xfe3f3de0, (tmp,), 0), INFO, (FREE, (address,), 0), (0xfe6165a8, (0, 0, 1), 0)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-28672)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    until(r, RECEIVER, 0xfe5e7c90)
    until(r, 0xfe5e7c91, 0xfe5e7d66, *calls)
    r.cpu.context_restore(saved)
    v.require(r.load(q+16) == 16 and r.load(q10+16) == 100+(int(forward)<<16)
              and r.load(ROOT+100) == 0xfffffffe, "worker state and queue depth")
    if forward:
        v.require(r.cpu.mem_read(ROWS, 12) == words(0, 0x200001, 0x10001), "command data")
        until(r, NEXT, CALL, (0x1284, (ENV,), 0))
        v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (BASE, 10, ROWS, 20), "command ten")
        v.require(body(r, [INFO, (DETAIL, (None, 0, ROWS, 20), 0), (DETAIL, (None, 0, ROWS, 0), 0),
                           (DETAIL, (None, 3), 0), (0xfe0afa00, (0x10001, 0x200001, 0, 0), 0)])
                  == FSM and r.load(q10+16) == 100, "command ten handled")


def trial(r, position=0, changed=False, use_gui=False):
    inbox = start(r)
    frame, deliveries = initial(r, position)
    saved = r.cpu.context_save()
    drain(r, deliveries, position)
    listener = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "index two")
    stage_three(r, inbox, listener)
    declare(r)
    fourth(r, frame, False, 0, False, install)
    v.require(r.cpu.mem_read(SLOTS, 40) == bytes(40) and r.load(ROOT+92) == HANDLE
              and r.load(ROOT+100) == 0xfffffffe, "initial table and state")
    before = enter_client(r, inbox, 0x9000, use_gui)
    remaining = deliver(r, before)
    if changed:
        r.store(ROOT+100, 1)
    seen = []
    for _, fn in PAIRS:
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: seen.append(pc+1), begin=fn-1, end=fn-1)
    dispatch(r, changed, 0)
    dispatch(r, False, 1)
    pair = [PAIRS[0][1]]*2
    first = [pair[0], PAIRS[1][1], pair[1]] if changed else pair
    v.require(seen == first+pair and r.load(SEQ+32) == remaining and r.load(CURRENT) == TASK,
              "no extra client reply")
    park_client(r, inbox, remaining)
    return remaining


def exercise(r):
    transport(r, 2, True, "prop")


def sweep(rom):
    for position in (0, 1):
        for changed in (False, True):
            for use_gui in (False, True):
                mask = trial(Replay(rom), position, changed, use_gui)
                print("PASS: notices", position, changed, use_gui, hex(mask))


if __name__ == "__main__":
    run("v980", exercise, [], "64 property turns before the file queue with prior completion")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
