# SPDX-License-Identifier: GPL-2.0-or-later
"""V531–540. Follow the power tail through acknowledgment and serial dispatch."""
from pathlib import Path
import sys

from test_startup_usb_abort_input import EMPTY_KEY, RELEASE
from test_startup_usb_power_inline import COPY, NEW, copy, direct
from test_startup_usb_power_request import TX_TABLE
from test_startup_usb_power_request import (ABORT, ANSWER, CAPACITY, CURRENT, DROP, ENVELOPE,
                                            FRAME, LOG, MAIL, MANAGER, PM_ENTRY, POWER_TASK,
                                            PROPERTY, REGS, RETURN, RX, SIGNAL, STAGES, SWITCH,
                                            Replay, dispatch, pause, pending, suspended, unchanged,
                                            until, words)
from test_startup_usb_abort_result import BUSY, END, GO, IN, LEVEL, MREQ, OUT, SIO3, START, port
from test_usb_replay import bundle, run, v, verify_v33

ACK, REPLY = ENVELOPE+16, 0x115700
REPLY_FRAME = bytes((1, 8, 8, 6, 0, 0, 2, 12, 0, 0))
IPC = 0xfe3f4278
INFO = (LOG, (140, 22), 0)
PROFILES = ("normal", "untracked", "skip", "errors")


def tail(r, profile):
    tracked = profile != "untracked"
    if profile == "skip":
        r.store(0x4928, 0)
    v.require(r.load(0x4928) == int(profile != "skip"), "peripheral flag")
    steps = []
    if profile != "skip":
        steps.append(INFO)
        result = int(profile == "errors")
        for group in (0x05000000, 0x02000000, 0x10000000):
            steps.extend([(0xfe46c852, (group,), result), (0xfe46c916, (group,), result)])
        steps.append((0xfe120b32, (), result))
    steps.extend([(0xfe465788, (), 0), INFO])
    if tracked:
        steps.append((NEW, (16,), ACK))
    until(r, 0xfe0f3125, IPC, *steps)
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (0x180f, 0, 0, 0)
              and r.load(CURRENT) == POWER_TASK and suspended(r, MANAGER)
              and r.load(MAIL+16) == CAPACITY+(int(tracked) << 16)
              and not r.load(MAIL) and not r.load(SIGNAL)
              and r.load(PROPERTY+28) == (ABORT if tracked else EMPTY_KEY), "IPC before dispatch")
    if tracked:
        v.require(words(r, ACK) == (PROPERTY, 5, r.load(0x4914), ABORT), "buffered token")
    return r.cpu.context_save()


def drain(r, worker, tracked=True):
    dispatch(r, worker, tracked=tracked)
    record = r.load(r.load(0x4914)+36)-28
    if tracked:
        until(r, RETURN+1, PM_ENTRY-1, (DROP, (ACK,), 0))
        v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == words(r, ACK)
                  and r.load(PROPERTY+28) == ABORT and r.load(record+12) == 1,
                  "change before tracked acknowledgment")
        r.code.append((0xfe54b93a, 0xfe54b93c))
        r.store(TX_TABLE+4*r.load(RX+12), REPLY)
        until(r, PM_ENTRY, RETURN, (LOG, (1, 3, None, ABORT), 0),
              (COPY, (None, None, 3), copy(r)), (COPY, (REPLY+5, None, 6), copy(r)), RELEASE)
        v.require(bytes(r.cpu.mem_read(REPLY+2, 10)) == REPLY_FRAME, "tracked group two reply")
    until(r, RETURN+1, SWITCH)
    v.require(r.load(PROPERTY+28) == EMPTY_KEY and not r.load(record+12)
              and r.load(MAIL+16) == CAPACITY and r.load(SIGNAL) == 0xc0003
              and bytes(r.cpu.mem_read(ANSWER+2, 9)) == FRAME, "local acknowledgment complete")
    unchanged(r)


def send(r, tracked=True):
    slot = r.load(RX+16)
    r.store(LEVEL, 0)
    r.store(GO, 0)
    r.store(IN, 0)
    frames = [(ANSWER, FRAME)]
    if tracked:
        frames.append((REPLY, REPLY_FRAME))
    v.require(r.load(RX+12) == (slot+len(frames)) % 50, "outgoing slots")
    for n, (ptr, frame) in enumerate(frames, 1):
        writes = port(r, MREQ, START)
        for i in range(0, frame[1], 2):
            expected = int.from_bytes(frame[2+i:4+i], "big")
            v.require(writes == [(OUT, expected), (GO, 1)] and r.load(RX+20) == i+2,
                      "ordered serial word")
            r.store(GO, 0)
            writes = port(r, SIO3, *([END] if i+2 == frame[1] else []))
            v.require(writes[0] == (BUSY, 0), "serial service")
            writes = writes[1:]
        v.require(not writes and not r.load(RX+20) and r.load(RX+16) == (slot+n) % 50
                  and not r.cpu.mem_read(ptr+2, 1)[0]
                  and r.load(SIGNAL) == (0xd0002 if n == len(frames) else 0xc0003),
                  "serial read index advanced")
        unchanged(r)


def trial(r, stage, profile):
    tracked = profile != "untracked"
    worker, frame, alarm = pending(r, stage, tracked=tracked)
    direct(r, frame, alarm, "between", tracked)
    tail(r, profile)
    pause(r)
    drain(r, worker, tracked)
    send(r, tracked)


def exercise(r):
    trial(r, "header", "normal")


def sweep(rom):
    for stage in STAGES:
        for profile in PROFILES:
            r = Replay(rom)
            trial(r, stage, profile)
            print("PASS: release", stage, profile, "messages", 1 if profile == "untracked" else 2,
                  "serial index", r.load(RX+16), "USB suspended")


if __name__ == "__main__":
    run("v540", exercise, [], "64 power abort acknowledgments followed by local serial retirement")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
