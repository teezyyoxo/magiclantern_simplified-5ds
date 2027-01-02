# SPDX-License-Identifier: GPL-2.0-or-later
"""V1001–1010. Follow a returning task through the OS exit and replacement selection."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_dispatch import CURRENT, TRAMPOLINE
from test_services import REGS, STACK, STOP, Replay
from test_startup_stage_consumer import ENTRY, SEQ
from test_startup_usb_handoff_decode import until
from test_startup_usb_priority_ties import CLIENT, IDLE, MANAGER, append, init, order, row
from test_usb_replay import bundle, run, v, verify_v33

COUNT, FREE, TIMER = 0x4644, 0x4680, 0x468c
EXIT, RETURN, RESTORE = 0x80001675, 0x80001735, 0xfe27d9e4
TAIL, IDENT, BASE = 0x10a800, 0x70003, 0x11c800
PATH = [(0x80001674, 0x80001746), (0x8000099c, 0x800009ec), (0x80002688, 0x800026c4),
        (0x80001b26, 0x80001bb6), (0x80000aae, 0x80000ad6), (0x80006e18, 0x80006e22)]


def byte(r, at):
    return r.cpu.mem_read(at, 1)[0]


def prepare(r, task, owned, tail, base):
    # The fixture owns just the exiting slot and an optional free predecessor.
    v.require(not any(r.load(at) for at in (COUNT, FREE, FREE+4)), "unused task accounting")
    r.store(COUNT, 1)
    if tail:
        r.store(FREE, TAIL)
        r.store(FREE+4, TAIL)
        r.cpu.mem_write(TAIL, bytes(8))
    r.store(task+64, IDENT)
    r.store(task+28, base)
    r.cpu.mem_write(task+74, bytes([128 if owned else 0]))
    r.code.extend(PATH)


def retired(r, task, picked, tail):
    v.require(r.load(CURRENT) == picked and r.cpu.reg_read(REGS[0]) == picked+80
              and not r.cpu.reg_read(REGS[1]), "replacement restore argument")
    v.require(byte(r, task+73) == 255 and byte(r, task+75) == 1 and byte(r, task+61) == 1
              and r.load(task+64) == IDENT & 65535 and not r.load(COUNT), "retired task")
    v.require(r.load(FREE) == (TAIL if tail else task) and r.load(FREE+4) == task
              and r.load(task) == (TAIL if tail else 0) and not r.load(task+4)
              and (not tail or r.load(TAIL+4) == task), "task free list")


def trial(r, tied, owned, tail, armed, deferred):
    task = MANAGER
    init(r, task)
    append(r, task)
    if tied:
        append(r, CLIENT)
    append(r, IDLE, 31)
    # Reset the menu counters for this isolated task table.
    for at in (COUNT, FREE, FREE+4):
        r.store(at, 0)
    prepare(r, task, owned, tail, BASE)
    r.store(task+12, ENTRY)
    r.store(task+16, SEQ)
    r.store(task+60, 0 if armed else 256)
    r.store(task+76, int(deferred) << 24)
    for p in (TIMER, TIMER+4):
        r.store(p, task+40 if armed else 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    # Here only the sequencer body, external CPU helpers and heap are supplied.
    until(r, TRAMPOLINE, RETURN-1, (0x80006f7c, (0,), 0), (ENTRY-1, (SEQ,), 0))
    start = RETURN
    if deferred:
        until(r, start, STOP)
        v.require(r.load(task+76) == 0x1010000 and r.load(CURRENT) == task
                  and r.load(COUNT) == 1 and r.load(task+64) == IDENT
                  and r.load(TIMER) == (task+40 if armed else 0), "deferred exit")
        order(r, task, *([CLIENT] if tied else []))
        # A second explicit call tests the now-eligible path only.
        r.cpu.mem_write(task+79, bytes(1))
        r.cpu.reg_write(REGS[0], task)
        start = EXIT
    calls = [(0x80006f3c, (0, 0), 0)] if armed else []
    if owned:
        calls.append((0x80001e64, (0, BASE), 0))
    until(r, start, RESTORE, *calls)
    retired(r, task, CLIENT if tied else IDLE, tail)
    v.require(not r.load(TIMER) and not r.load(TIMER+4), "timer removed")
    if tied:
        order(r, CLIENT)
    else:
        v.require(not any(r.cpu.mem_read(row(), 8)), "ready row released")


def exercise(r):
    trial(r, True, True, True, True, False)


if __name__ == "__main__":
    run("v1010", exercise, [], "64 task exits with a waiting equal-priority successor")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for args in product((False, True), repeat=5):
        trial(Replay(rom), *args)
        print("PASS: exit", *map(int, args), "peer" if args[0] else "idle")
