# SPDX-License-Identifier: GPL-2.0-or-later
"""V481–490. Distinguish the power abort subscriber from the outgoing USB report."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_abort_input import (ACK, EMPTY_KEY, FSM, LOG, PM_ENTRY, PROPERTY,
                                          STAGES, UC_ARM_REG_LR, UC_ARM_REG_SP, copy, message,
                                          serial, unchanged, until)
from test_startup_usb_abort_receive import receive, wake
from test_startup_usb_report_queue import ALLOC, COPY, MAIL, SWITCH, words
from test_startup_usb_report_owner import FREE, RETURN
from test_startup_usb_report_wake import RX_LIMIT, pending, schedule
from test_usb_replay import bundle, run, v, verify_v33

TABLE, KEYS, DATA = 0x113000, 0xfe742874, 0x113100
ROWS, OWNERS, RECORDS, TOKEN = 0xfe9fbf24, 0x113200, 0x113300, 0x113500
ABORT, RECORD, SEQUENCE = 0x80010002, RECORDS+128, 0x113600
POWER, EXECUTE, MASK = 0x4908, 0x4910, 0x492c


def owners(r):
    saved = r.cpu.context_save()
    r.store(PROPERTY+28, EMPTY_KEY)
    r.code.extend([(0xfe4661f4, 0xfe466226), (0xfe0fcf2c, 0xfe0fcfbe),
                   (0xfe2e1458, 0xfe2e14a4), (0xfe34ff1a, 0xfe35008a),
                   (0xfe0f2a20, 0xfe0f2a26), (0xfe0f2c68, 0xfe0f2d3c),
                   (0xfe0f2aa6, 0xfe0f2b42), (0xfe0f2b4c, 0xfe0f2c36),
                   (0xfe2de7e2, 0xfe2de7f8), (0xfe54bb48, 0xfe54bb58)])
    power_token = r.load(0x4914)
    if hasattr(r, "token"):
        # The menu harness already installed a monitored subscriber. Reconnect
        # its record to the isolated bucket without replacing any callback.
        record = r.load(power_token+36)-28
        v.require(power_token == r.token and r.load(power_token+4) == r.s["observe_power"]
                  and r.load(record) == ABORT and r.load(record+4) == EMPTY_KEY
                  and r.load(record+24) == r.load(r.load(0xa344)+4)
                  and r.load(record+32) == power_token+36, "menu power owner")
        v.require(r.load(0x4928) == 1 and not r.load(EXECUTE), "installed defaults")
        bucket = 0x30860+8*(39+2)
        tail = r.load(bucket)
        r.store(record+16, tail)
        r.store(record+20, bucket)
        r.store(tail+4, record+16)
        r.store(bucket, record+16)
        return
    copy(r)(POWER, 0xfeeab028, 0x94)
    r.store(0x4934, 1)
    for i in range(13):
        bucket = 0x30860+8*(39+i)
        if i not in (1, 2):
            r.store(bucket, bucket)
            r.store(bucket+4, bucket)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-40960)
    pairs = [(0xfe464784, (1, 8), TABLE)]
    for i in (0, 1):
        ptr = RECORDS+128*i
        pairs.extend([(ALLOC, (36,), ptr), (COPY, (ptr+4, ROWS+16*i+12, 4), copy(r)),
                      (ALLOC, (24,), OWNERS+32*i)])
    until(r, 0xfe2e1459, STOP, *pairs)
    v.require(r.load(TABLE+4) == OWNERS+32 and r.load(RECORD) == ABORT
              and r.load(RECORD+4) == EMPTY_KEY, "power owners")
    for i, value in enumerate((0xfe0f2c7b, 0, 0xfe0f2a21, 6)):
        r.store(DATA+4*i, value)
    copy(r)(DATA+16, KEYS, 24)
    steps = [(ALLOC, (84,), TOKEN), (LOG, (140, 3), 0), (LOG, (0, 22), 0),
             (ALLOC, (36,), RECORDS+64), (LOG, (0, 22), 0)]
    steps.extend((ALLOC, (36,), RECORDS+i*64) for i in range(3, 6))
    v.require(message(r, 3, DATA, 40, *steps, (FREE, (DATA,), 0)) == FSM
              and r.load(0x4914) == TOKEN and r.load(RECORD+32) == TOKEN+36
              and r.load(0x4928) == 1, "power subscriber")
    r.cpu.context_restore(saved)


def prepare(r, stage, priority=20):
    alarm = RX_LIMIT if stage == "receive" else None
    manager, saved = schedule(r, pending(r, stage), alarm, priority)
    serial(r, "complete")
    owners(r)
    return manager, saved, alarm


CHANNEL, QUEUE = 0x2000c, MAIL+44
TIMER, TIMEOUT, MEDIA = 0xfe46d90c, 0xfe0f2a81, 0xfe0f2a9d


def start(r, saved, alarm, value, tracked, at=15002):
    v.require(not tracked or value != EMPTY_KEY, "default control is untracked")
    data = value.to_bytes(4 if value == EMPTY_KEY else 1, "little")
    packet = receive(r, 2, 12, data, int(tracked))
    wake(r, saved, packet, alarm, at)
    title = r.load(0xfe742870)
    steps = [ACK] if tracked else []
    if value == EMPTY_KEY:
        steps.append((LOG, (0, 22), 0))
    else:
        steps.extend([(LOG, (140, 22), 0), (LOG, (0, 3, None, title, 2), 0),
                      (ALLOC, (36,), SEQUENCE), (0xfe3f4460, (title, 10), CHANNEL),
                      (0xfe3f4478, (title, 17, 4096, 0xfe0fce89, SEQUENCE), 0x124),
                      (0xfe52a4cc, (140,), 0), (0xfe5a8286, (17, 1, MEDIA, 128), 0),
                      (TIMER, (400, TIMEOUT, TIMEOUT, 0), 74)])
    if tracked:
        steps.append((LOG, (1, 3, None, ABORT), 0))
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in steps)]
    until(r, PM_ENTRY, RETURN, *steps)
    record = r.load(r.load(0x4914)+36)-28
    v.require(r.load(record+4) == value and r.load(record+12) == int(tracked)
              and r.load(PROPERTY+28) == (ABORT if tracked else EMPTY_KEY), "subscriber value")
    if value == EMPTY_KEY:
        v.require(not r.load(EXECUTE) and r.load(MASK) == 0x8000, "default value")
    else:
        v.require(r.load(EXECUTE) == SEQUENCE and r.load(MASK) == 128
                  and words(r, SEQUENCE+20) == (0x4980, 2, 0, 128)
                  and r.load(0x498c) == 0x8000, "two power stages")
    until(r, RETURN+1, SWITCH)
    unchanged(r)
    return r.cpu.context_save()


def trial(r, stage, value, tracked):
    _, saved, alarm = prepare(r, stage)
    start(r, saved, alarm, value, tracked)


def exercise(r):
    trial(r, "header", 0, True)


def sweep(rom):
    for stage in STAGES:
        for value, tracked in ((EMPTY_KEY, False), (0, False), (0, True), (101, True)):
            r = Replay(rom)
            trial(r, stage, value, tracked)
            print("PASS: power", stage, value, int(tracked),
                  "sequence" if r.load(EXECUTE) else "default", "mask", r.load(MASK))


if __name__ == "__main__":
    run("v490", exercise, [], "64 incoming power aborts with a separate two-stage sequence")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
