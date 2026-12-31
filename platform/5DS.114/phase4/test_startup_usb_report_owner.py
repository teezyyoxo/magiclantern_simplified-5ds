# SPDX-License-Identifier: GPL-2.0-or-later
"""V411–420. Run message 6 through the registered property error owner."""
from pathlib import Path
import sys

from test_startup_heap import FREE, TABLE, WORKER as DISPATCH
from test_startup_report import ACTION_KEY
from test_startup_usb_report_queue import (ALLOC, CAPACITY, COPY, CURRENT, DROP, ERROR_KEY, LIMIT,
                                           LOG, MAIL, MANAGER, NEW, PACKET, PM_ENTRY, PROPERTY, REGS,
                                           RING, SLOT, STACK, STAGES, THREAD, UC_ARM_REG_LR,
                                           UC_ARM_REG_SP, Replay, copy, suspended, trial, until, words)
from test_usb_replay import bundle, run, v, verify_v33

FSM, JOB, RECORD, TOKEN, ACTION = (0x10e000+128*i for i in range(5))
FIRST, BUCKET = 0x4530, 0x30860+8*(3*13+2)
RETURN = 0x250a


def install(r):
    r.code.extend([*DISPATCH, (0x2338, 0x23f8), (0xfe0eff4a, 0xfe0eff68),
                   (0xfe46605c, 0xfe4660d4), (0xfe34d594, 0xfe34d6cc),
                   (0xfe350274, 0xfe3503d2), (0xfe0efd1e, 0xfe0efdac),
                   (0xfe0ef69e, 0xfe0ef6a0), (0xfe0ef286, 0xfe0ef288),
                   (0xfe3518f0, 0xfe35190e), (0xfe350a5a, 0xfe350b1c),
                   (0xfe34f856, 0xfe34faa2)])
    for offset in (0, 4):
        r.store(BUCKET+offset, BUCKET)
        r.store(BUCKET-8+offset, BUCKET-8)
    r.cpu.mem_write(FSM, bytes(640))
    r.store(FIRST, 0)
    r.store(0xa2c8, FSM)
    r.store(PROPERTY+8, FSM)
    r.store(PROPERTY+12, 1)
    for i, value in enumerate((r.load(0x35b4), 0, 0, 0x2357, TABLE, 27, 1, 0)):
        r.store(FSM+4*i, value)
    v.require(r.load(TABLE+52) == 0xfe350275, "message six dispatch row")


def register(r):
    # Replay the registration producer and dispatch its arguments synchronously.
    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-28672)
    until(r, 0xfe0eff4b, 0xfe465a94, (ALLOC, (32,), JOB), (COPY, (JOB+28, FIRST, 4), copy(r)))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[1:]) == (PROPERTY, 0, JOB)
              and r.load(r.cpu.reg_read(UC_ARM_REG_SP)) == 32, "error registration arguments")
    for reg, arg in zip(REGS, (PROPERTY, 0, JOB, 32)):
        r.cpu.reg_write(reg, arg)
    r.cpu.reg_write(UC_ARM_REG_LR, RETURN+1)
    until(r, PM_ENTRY, RETURN, (ALLOC, (36,), RECORD), (COPY, (RECORD+4, JOB+28, 4), copy(r)),
          (ALLOC, (24,), TOKEN), (FREE, (JOB,), 0))
    v.require(r.load(BUCKET+4) == RECORD+16 and r.load(RECORD) == ERROR_KEY
              and r.load(RECORD+24) == TOKEN and r.load(TOKEN+12) == 0xfe0efd21, "error owner")
    r.cpu.context_restore(saved)


def dispatch(r, profile="installed"):
    install(r)
    if profile != "late":
        register(r)
    if profile == "prior":
        r.store(FIRST, 5)
    steps = [(LOG, (139, 22), 0)]
    if profile == "installed":
        steps.extend([(LOG, (139, 22, 0xfe0f0134, 0x65, 0xfe0f0120), 0),
                      (ALLOC, (14,), ACTION), (COPY, (ACTION+12, None, 2), copy(r)),
                      (NEW, (16,), SLOT+16)])
    if profile == "late":
        steps = [(LOG, (1, 3, None, ERROR_KEY), 0)]
    until(r, PM_ENTRY, RETURN, *steps, (FREE, (PACKET,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == FSM and suspended(r, MANAGER)
              and r.load(CURRENT) == THREAD, "worker returned")
    if profile == "installed":
        v.require(r.load(FIRST) == 29 and words(r, ACTION, 3) == (1, ACTION_KEY, 2)
                  and bytes(r.cpu.mem_read(ACTION+12, 2)) == bytes([0x65, 1])
                  and words(r, SLOT+16) == (PROPERTY, 6, ACTION, 14)
                  and r.load(MAIL+16) == CAPACITY+65536 and r.load(RING+4) == SLOT+16,
                  "queued abort request")
    else:
        if profile == "late":
            register(r)
        v.require(r.load(FIRST) == (5 if profile == "prior" else 0)
                  and r.load(MAIL+16) == CAPACITY and not r.load(ACTION), "no abort queued")


def take_action(r):
    until(r, RETURN+1, PM_ENTRY-1, (DROP, (SLOT+16,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PROPERTY, 6, ACTION, 14)
              and r.load(MAIL+16) == CAPACITY, "action dequeued")


def route(r, stage, profile):
    trial(r, stage)
    dispatch(r, profile)
    if profile == "installed":
        take_action(r)


def exercise(r):
    route(r, "receive", "installed")


def sweep(rom):
    for stage in STAGES:
        for profile in ("installed", "late", "prior"):
            r = Replay(rom)
            route(r, stage, profile)
            print("PASS: owner", stage, profile, "first value", r.load(FIRST),
                  "abort dequeued", profile == "installed")


if __name__ == "__main__":
    run("v420", exercise, [], "64 USB errors through registration, lookup and abort dequeue")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
