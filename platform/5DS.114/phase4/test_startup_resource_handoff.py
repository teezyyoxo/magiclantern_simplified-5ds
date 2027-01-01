# SPDX-License-Identifier: GPL-2.0-or-later
"""V711–720. Carry the timer callback into a real queue and resolve IRQ return."""
from pathlib import Path
import sys

from test_services import REGS, STACK, STOP, Replay
from test_startup_resource_interval import (ACTIVE, ASSERT, CURRENT, DEFER, DISPATCH, EVENT,
                                            GATE, OBJECT, TASK, arm, prepare, tick)
from test_startup_usb_priority_block import (BLOCK, CLIENT, HANDLE, MANAGER, NATIVE,
                                             OUT, Q, SWITCH, UC_ARM_REG_LR,
                                             UC_ARM_REG_SP, append, mask, row, segment)
from test_startup_usb_priority_ties import IDLE, PICK, init
from test_startup_usb_tick_return import irq_return
from test_startup_worker import DATA, MSG, STAGE, words
from test_usb_replay import bundle, run, v, verify_v33

POST_CODE = [(DISPATCH, DISPATCH+38), (STAGE, STAGE+4), (0x25fa, 0x263c), *NATIVE]
PRIORITY, LIMIT = 17, 200


def queue(r, q, capacity, data):
    r.cpu.mem_write(q, bytes(44))
    for offset, value in ((16, capacity), (20, data), (36, 0x10000)):
        r.store(q+offset, value)


def inbox(r, handle):
    r.code.extend(POST_CODE)
    r.store(TASK, r.load(0x35b8))
    r.store(TASK+8, 1)
    r.store(TASK+16, handle)
    r.store(TASK+20, 0xfe40f7d7)


def setup(r, waiting, priority=25):
    init(r, CLIENT if waiting else MANAGER)
    prepare(r, False)
    mask(r, False)
    inbox(r, HANDLE)
    r.store(0x46bc, 2)
    r.store(0x5d50, Q-44)
    queue(r, Q, LIMIT, DATA)
    if waiting:
        append(r, CLIENT, PRIORITY)
        append(r, IDLE, 32)
        r.store(CURRENT+12, row(PRIORITY))
        r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
        r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        for reg, arg in zip(REGS, (HANDLE, OUT, 0)):
            r.cpu.reg_write(reg, arg)
        r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
        segment(r, BLOCK, SWITCH, [])
        v.require(r.load(Q) == CLIENT and r.load(Q+12) == 1 and not r.load(OUT),
                  "worker blocked")
        v.require(r.load(CURRENT) == IDLE, "worker yielded")
    append(r, MANAGER, priority)
    Replay.call(r, PICK, (), MANAGER)
    # Supply the selected background context before the first timer interrupt.
    r.store(CURRENT, MANAGER)


def expire(r, repeats, full=False):
    arm(r, repeats)
    for _ in range(10):
        tick(r)
    calls = [(0x10ea, (16,), MSG)] if repeats else []
    if full:
        calls.extend([(0x1284, (MSG,), 0), (ASSERT, (None, None, 0x247), 0)])
    r.store(CURRENT+4, 1)
    r.store(0x44d0, 1)
    Replay.call(r, r.load(0x449c), (), None, *calls, limit=4000)
    r.store(0x44d0, 0)
    v.require(r.load(GATE) == 1 and not r.load(DEFER) and r.load(ACTIVE) == ACTIVE
              and r.load(CURRENT) == MANAGER, "callback returned before selection")
    if repeats:
        v.require(r.cpu.mem_read(MSG, 16) == words(OBJECT, EVENT, 0, 0), "event 29 payload")


def blocked(r, priority, repeats):
    setup(r, True, priority)
    expire(r, repeats)
    v.require(r.load(Q+16) == LIMIT and not r.load(Q+24)
              and r.load(OUT) == (MSG if repeats else 0)
              and r.load(Q) == (0 if repeats else CLIENT), "direct handoff or no message")
    selected = CLIENT if repeats and priority > PRIORITY else MANAGER
    irq_return(r, selected)
    if repeats and priority == PRIORITY:
        v.require(r.load(MANAGER+4) == CLIENT and r.load(CLIENT) == MANAGER, "equal FIFO")
    return selected == CLIENT


def buffered(r, depth, tail):
    setup(r, False)
    head = (tail-depth) % LIMIT
    r.store(Q+16, depth << 16 | LIMIT)
    r.store(Q+24, (head << 16) | tail)
    addr = DATA+4*tail
    r.store(addr, 0x1234)
    full = depth == LIMIT
    expire(r, 2, full)
    irq_return(r, MANAGER)
    v.require(r.load(addr) == (0x1234 if full else MSG)
              and r.load(Q+16) >> 16 == min(LIMIT, depth+1)
              and r.load(Q+24) == (head << 16 | (tail+int(not full)) % LIMIT),
              "buffer depth and contents")


def exercise(r):
    blocked(r, 25, 3)


def sweep(rom):
    for priority in (1, 16, 17, 18, 25, 31):
        for repeats in (0, 1, 8):
            woke = blocked(Replay(rom), priority, repeats)
            print("PASS: selection", priority, repeats, woke)
    for depth in (0, 1, 100, 199, 200):
        for tail in (0, 1, 199):
            buffered(Replay(rom), depth, tail)
            print("PASS: buffer", depth, tail)


if __name__ == "__main__":
    run("v720", exercise, [], "64 direct handoffs from the timer interrupt to a priority 17 worker")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
