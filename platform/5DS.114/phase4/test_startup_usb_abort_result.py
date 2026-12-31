# SPDX-License-Identifier: GPL-2.0-or-later
"""V431–440. Check what a local abort transmission actually completes."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from test_peer_link import BUSY, GO, IN, MREQ, OUT, SIO, SIO3
from test_services import STOP
from test_startup_abort import END, START, WORDS
from test_startup_serial import RECEIVER
from test_startup_usb_abort_dispatch import (BUFFER, CURRENT, FIRST, IDLE, MAIL, MANAGER,
                                             RX, SIGNAL, STACK, STAGES, THREAD, TX_TABLE,
                                             UC_ARM_REG_SP, Replay, deliver, suspended, until)
from test_startup_usb_bulk_recovery import CLIENT, DONE, HELD, LOCK, PRIVATE, Q, WORKER
from test_startup_usb_report_queue import UC_ARM_REG_LR
from test_usb_replay import bundle, run, v, verify_v33

LEVEL, EDGE, EMPTY = SIGNAL+4, SIGNAL+8, SIGNAL+64


def fixture(r):
    r.code.extend(RECEIVER)
    r.cpu.mem_map(SIO, 4096)
    v.require((r.load(0xfe323d64), r.load(0xfe323d74)) == (MREQ, SIO3), "handler pair")
    for off in (4, 8, 20, 24, 28, 32, 36):
        r.store(RX+off, 0)
    r.store(RX+48, LEVEL)
    r.store(RX+52, EDGE)
    r.store(LEVEL, 0)
    r.store(TX_TABLE+4*r.load(RX+12), EMPTY)
    r.store(TX_TABLE+200, EMPTY)
    r.store(EMPTY, 0)


def port(r, entry, *calls):
    writes = []

    def record(cpu, access, ptr, size, value, data):
        v.require(size == 4 and ptr in (BUSY, OUT, GO), "serial write")
        writes.append((ptr, value))

    hook = r.cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=SIO, end=SIO+4095)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-32768)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    try:
        until(r, entry, STOP, *calls)
    finally:
        r.cpu.hook_del(hook)
    return writes


def unchanged(r):
    v.require(r.load(FIRST) == 29 and r.load(MAIL) == THREAD and r.load(CURRENT) == IDLE
              and suspended(r, MANAGER) and r.load(PRIVATE) == WORKER and r.load(Q) == CLIENT
              and r.load(HELD) and not r.load(LOCK+8) and not r.load(DONE+8),
              "no USB completion or startup resumption")


def clock(r, deferred=False):
    if deferred:
        r.store(BUSY, 1)
        v.require(not port(r, MREQ) and r.load(RX+24) == 1, "request deferred")
    r.store(GO, 0)
    r.store(IN, 0)
    writes = port(r, SIO3, *([END] if r.load(RX+20) == 8 else []))
    v.require(writes[0] == (BUSY, 0) and not r.load(RX+24), "request flag cleared")
    return writes[1:]


def serial(r, mode):
    fixture(r)
    slot = r.load(RX+16)
    if mode == "quiet":
        v.require(r.load(RX+20) == 0 and r.cpu.mem_read(BUFFER+2, 1)[0] == 1, "still queued")
        unchanged(r)
        return
    writes = port(r, MREQ, START)
    for i, expected in enumerate(WORDS):
        v.require(writes == [(OUT, expected), (GO, 1)] and r.load(RX+20) == (i+1)*2
                  and r.load(RX+16) == slot and r.cpu.mem_read(BUFFER+2, 1)[0] == 2, "abort word")
        unchanged(r)
        if mode == "partial" and i == 1:
            return
        if mode in ("paused", "continued") and i == 0:
            r.store(LEVEL, 1 << 16)
            v.require(not clock(r), "high level pauses outgoing slot")
            r.store(LEVEL, 0)
            v.require(not port(r, MREQ) and not r.load(GO) and r.load(RX+20) == 2
                      and r.cpu.mem_read(BUFFER+2, 1)[0] == 2, "low request leaves slot active")
            unchanged(r)
            if mode == "paused":
                return
            r.store(LEVEL, 1 << 16)
            v.require(port(r, MREQ) == [(OUT, 0), (GO, 1)], "separate incoming clock")
            r.store(LEVEL, 0)
        writes = clock(r, mode == "deferred" and i == 3)
    v.require(not writes and not r.load(GO) and r.load(RX+16) == (slot+1) % 50
              and not r.load(RX+20) and not r.cpu.mem_read(BUFFER+2, 1)[0]
              and r.load(SIGNAL) == 0xd0002 and not port(r, MREQ), "slot retired without another transmit")
    unchanged(r)


def exercise(r):
    deliver(r, "receive", slot=49)
    serial(r, "continued")


def sweep(rom):
    for n, stage in enumerate(STAGES):
        for mode in ("quiet", "partial", "paused", "continued", "complete", "deferred"):
            r = Replay(rom)
            deliver(r, stage, slot=49 if n % 2 else 0)
            serial(r, mode)
            print("PASS: serial", stage, mode, "slot state", r.cpu.mem_read(BUFFER+2, 1)[0],
                  "offset", r.load(RX+20), "manager suspended")


if __name__ == "__main__":
    run("v440", exercise, [], "64 abort frames paused and continued with manager still suspended")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
