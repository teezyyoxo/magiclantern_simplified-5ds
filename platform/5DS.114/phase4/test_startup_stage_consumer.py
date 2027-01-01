# SPDX-License-Identifier: GPL-2.0-or-later
"""V801–810. Consume the buffered resource post with the startup sequencer."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_resource_usb_delivery import (CLOCK, COMPLETE, CURRENT, DATA, INBOX, LOG, SEQ,
                                                TIMER, VECTOR, append, begin, bulk,
                                                dispatch, init, mask, page, pulse, until)
from test_startup_services import TABLE
from test_usb_replay import bundle, run, v, verify_v33

ENTRY, AGAIN, FILE = 0xfe0fce89, 0xfe0fce8f, 0xfe0f08dc
STACK_TOP, CONSUMER = 0x332000, 0x330000
STAGES = [(0x110, 0xfe0efe0d), (0x208, FILE+1), (0x106080, 0xfe0f0aeb),
          (0xc00, 0xfe0f0f43), (0x4080, 0xfe0f11dd), (0x209000, 0xfe0f12d1)]


def setup(r):
    init(r, bulk.IDLE)
    mask(r, False)
    append(r, bulk.IDLE, 31)
    r.store(0x5d50, 0x101000)
    page(r, VECTOR)
    r.store(VECTOR+8*TIMER, 0xfe0f786f)
    r.store(CLOCK, 0)
    r.store(CLOCK+4, 0)


def stage(r):
    for ptr in (CONSUMER, STACK_TOP-4):
        page(r, ptr)
    r.cpu.mem_write(TABLE, bytes(r.cpu.mem_read(0xfeeaa720+TABLE-0x4000, 72)))
    for i, (bits, callback) in enumerate(STAGES):
        entry = TABLE+12*i
        v.require((r.load(entry), r.load(entry+4), r.load(entry+8)) == (bits, callback, 0),
                  "primary startup table")
    r.code.extend([(ENTRY-1, 0xfe0fcfbe)])
    name = r.load(0xfe741e48)
    before = r.code
    r.code = [(a, b) for a, b in before if not any(a <= p < b for p in (0xfe3f4460, 0xfe3f4478))]
    Replay.call(r, 0xfe0fcf2d, (25, 0x2800, name, TABLE, 6), SEQ,
                (LOG, (0, 3), 0), (0xfe3f4510, (36,), SEQ), (0xfe3f4460, (name, 10), INBOX),
                (0xfe3f4478, (name, 25, 0x2800, ENTRY, SEQ), 0x140))
    r.code = before
    v.require(r.load(SEQ+16) == 1 and r.load(SEQ+20) == TABLE and r.load(SEQ+24) == 6
              and not r.load(SEQ+28) and r.load(SEQ+32) == 0x110, "sequencer initialized")


def signal(r, bits):
    Replay.call(r, COMPLETE, (bits,), 0, (LOG, (0, 2), 0), (LOG, (0, 3), 0))


def advance(r, start, index, *services):
    until(r, start, 0xfe0fceee, (LOG, (0, 5, None, None, index), 0), *services)
    v.require(r.load(SEQ+28) == index+1 and r.load(SEQ+32) == STAGES[index+1][0],
              "sequencer mask before returning to receive")


def seed(r, q, serial):
    stage(r)
    signal(r, 0x110)
    v.require(r.load(q+16) >> 16 == 1 and r.load(DATA) == 0, "first post")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], SEQ)
    advance(r, ENTRY, 0, (0xfe0efe0c, (0, 0, 0), 0))
    context = r.cpu.context_save()
    if serial:
        signal(r, 8)
    v.require(r.load(q+16) == 10 and r.load(SEQ+32) == (0x200 if serial else 0x208),
              "first message consumed")
    return context


def trial(r, status, order, delay):
    setup(r)
    state = begin(r, order != "first", 48, status)
    q, worker, visits, inbox = state[:4]
    saved = seed(r, inbox, order == "first")
    for ms in range(10, 221, 10):
        wake = ms == 110
        pulse(r, ms, worker if wake else None, post=wake)
        if wake:
            dispatch(r, q, worker, visits, *state[-1])
            if order == "last":
                v.require(r.load(SEQ+32) == (8 if status else 0x208)
                          and r.load(inbox+16) == 10, "serial still pending")
                signal(r, 8)
        if ms == 110+delay:
            released = bool(status) and order != "missing"
            v.require(r.load(inbox+16) >> 16 == int(released) and r.load(SEQ+28) == 1
                      and r.load(SEQ+32) == ((0 if status else 0x200) |
                                            (8 if order == "missing" else 0)), "stage ownership")
            if released:
                v.require(r.load(DATA+4) == 1, "second post in next ring slot")
                r.cpu.context_restore(saved)
                until(r, 0xfe0fceef, AGAIN-1)
                advance(r, AGAIN, 1, (FILE, (0, 0, 0), 0))
            v.require(r.load(inbox+16) == 10, "no duplicate post")
    v.require(r.load(SEQ+28) == 1+int(bool(status) and order != "missing")
              and r.load(inbox+16) == 10, "single advance")


def exercise(r):
    trial(r, 1, "first", 0)


def sweep(rom):
    for status in (0, 1, 2):
        for order in ("first", "last", "missing"):
            for delay in (0, 10, 110):
                trial(Replay(rom), status, order, delay)
                print("PASS: consumer", status, order, delay, int(bool(status) and order != "missing"))


if __name__ == "__main__":
    run("v810", exercise, [], "64 stage consumers after one storage notification")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
