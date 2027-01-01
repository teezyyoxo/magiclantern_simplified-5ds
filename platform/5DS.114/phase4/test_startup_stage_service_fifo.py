# SPDX-License-Identifier: GPL-2.0-or-later
"""V851–860. Consume the original file-stage envelopes on two worker stacks."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_stage_consumer import AGAIN, append, begin, dispatch, page, pulse, seed, setup
from test_startup_stage_handoff import (CURRENT, ENVELOPES, FILE_BOX, FM, LOG, PICK, PM, PM_BOX,
                                         REG, SEQ, SWITCH, bulk, file_services, queue, until, words)
from test_startup_tasks import FM_ENTRY, PM_ENTRY
from test_usb_replay import bundle, run, v, verify_v33

PROP, FILE = 0x335000, 0x335100
RINGS = 0x33a000
WORK = {PROP: (PM_BOX, PM_ENTRY, 20, 0x338000, 512),
        FILE: (FILE_BOX, FM_ENTRY, 25, 0x33a000, 2000)}
LOOP, NEXT, CALL = 0x24db, 0x24e3, 0x2508


def slot(r, task):
    return r.load(0x5d50)+44*(12+int(task == FILE))


def depth(r, task):
    return r.load(slot(r, task)+16) >> 16


def install(r, prior=False, gates=0):
    calls, messages, _ = file_services(r, prior, gates)
    for addr in range(PROP, RINGS+0x3000, 4096):
        page(r, addr)
    for task, (box, entry, _, _, capacity) in WORK.items():
        r.store(box+20, entry)
        queue(r, slot(r, task), capacity, RINGS+4096*int(task == FILE))
    r.code.extend([(0x2488, 0x2514)])
    return calls, messages


def start(r, status=1):
    setup(r)
    state = begin(r, False, 48, status)
    q, worker, visits, inbox = state[:4]
    saved = seed(r, inbox, True)
    for ms in range(10, 111, 10):
        pulse(r, ms, worker if ms == 110 else None, post=ms == 110)
    dispatch(r, q, worker, visits, *state[-1])
    r.cpu.context_restore(saved)
    until(r, 0xfe0fceef, AGAIN-1)
    return inbox


def pick(r, tasks, first):
    for task in tasks:
        append(r, task, WORK[task][2])
    Replay.call(r, PICK, (), first)
    r.store(CURRENT, first)


def enter(r, task):
    box, _, _, top, _ = WORK[task]
    v.require(r.load(CURRENT) == task, "worker selected")
    r.cpu.reg_write(UC_ARM_REG_SP, top)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], box)
    return LOOP


def receive(r, task, start_pc, ptr, args):
    before = depth(r, task)
    v.require(before and r.cpu.mem_read(ptr, 16) == words(*args), "queued record")
    until(r, start_pc, CALL, (0x1284, (ptr,), 0))
    v.require(depth(r, task) == before-1 and r.load(CURRENT) == task
              and tuple(r.cpu.reg_read(reg) for reg in REGS) == args,
              "envelope released and four arguments preserved")


def park(r, task, following):
    until(r, NEXT, SWITCH)
    q = slot(r, task)
    v.require(r.load(q) == task and r.load(q+12) == 1 and r.load(q+16) == WORK[task][4]
              and r.load(CURRENT) == following, "empty receive selected successor")


def trial(r, status, prior, order):
    inbox = start(r, status)
    calls, messages = install(r, prior)
    until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 1), 0), *calls)
    expected = 0x2080 if prior else 0x102080
    v.require(r.load(SEQ+32) == expected and (depth(r, PROP), depth(r, FILE)) == (4, 2),
              "file stage posts")
    tasks = (PROP, FILE) if order == "prop" else (FILE, PROP)
    delayed = order == "delayed"
    first, other = (FILE, PROP) if delayed else (PROP, FILE)
    pick(r, tasks[:1] if delayed else tasks, first)
    for task in (first, other):
        if delayed and task == PROP:
            pick(r, (PROP,), PROP)
        pc = enter(r, task)
        for index in (range(4) if task == PROP else (4, 5)):
            ptr, args = messages[index]
            v.require(ptr == ENVELOPES+16*index and args[0] == (PM if task == PROP else FM),
                      "original service envelope")
            if task == PROP:
                count = (11, 37, 4, 6)[index]
                v.require(args[1:] == (3, REG+256*index, 16+4*count)
                          and r.load(args[2]+12) == count, "registration payload")
            receive(r, task, pc, ptr, args)
            # Here only the callback return is supplied. Later runs enter the handlers.
            until(r, CALL+1, 0x250a, (WORK[task][1]-1, args, 0))
            pc = NEXT
        park(r, task, other if task == first and not delayed else bulk.IDLE)
    v.require(r.load(SEQ+32) == expected and r.load(inbox+16) == 10
              and r.load(FM+64) == 0x80, "transport alone supplied no completion")
    return first


def exercise(r):
    trial(r, 1, False, "file")


def sweep(rom):
    for status in (1, 2):
        for prior in (False, True):
            for order in ("prop", "file", "delayed"):
                first = trial(Replay(rom), status, prior, order)
                print("PASS: FIFO", status, prior, order, "property" if first == PROP else "file")


if __name__ == "__main__":
    run("v860", exercise, [], "64 stage deliveries with six native receives and two empty waits")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
