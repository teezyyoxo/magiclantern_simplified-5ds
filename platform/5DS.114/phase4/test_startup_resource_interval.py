# SPDX-License-Identifier: GPL-2.0-or-later
"""V701–710. Run the resource timer gate, allocation and periodic expiry."""
from pathlib import Path
import sys

from test_services import Replay
from test_startup_ipc_idle_recovery import periodic
from test_startup_serial import MASK
from test_startup_sources import ENTRY, OBJECT
from test_startup_usb_power_gui import page
from test_startup_usb_priority_ties import CURRENT, kernel
from test_startup_worker import ACTIVE, CLOCK, EVENT, FREE, LOG, TASK
from test_usb_replay import bundle, run, v, verify_v33

GATE, DEFER, HANDLE, TARGET = 0x7670, 0x7674, 0x7678, 0x767c
ACTION, EXPIRE, DISPATCH = 0xfe141a8c, 0xfe1428d9, 0xfe40f584
ALLOC, ASSERT = 0xfe46d90d, 0xfe54d084
COUNT, POOL, PERIODIC = 0x5cb0, 0x5c90, 0x80004d35


def prepare(r, standalone=True):
    if standalone:
        kernel(r)
    for address in (OBJECT, TASK, GATE):
        page(r, address)
    r.cpu.mem_write(GATE, bytes(r.cpu.mem_read(0xfeeaa720+GATE-0x4000, 16)))
    v.require(r.load(GATE) == 1 and not r.load(DEFER), "initial permission")
    r.store(OBJECT+4, TASK)
    r.code.extend([*MASK, (EXPIRE-1, 0xfe142994)])
    periodic(r)


def request(r, first, error=0):
    calls = [(ACTION, (OBJECT,), 0)] if first else []
    if error:
        calls.extend([(LOG, (0x44, 6), 0),
                      (ASSERT, (None, None, 0x60a if error == 23 else 0x60d), 0)])
    Replay.call(r, ENTRY+1, (OBJECT,), None, *calls)


def arm(r, repeats=0):
    before = r.load(COUNT)
    due = r.load(CLOCK)+110
    request(r, True)
    node = r.load(ACTIVE+4)
    handle = r.load(HANDLE)
    v.require(r.load(node+20) == due and r.load(node+24) == EXPIRE
              and r.load(node+28) == r.load(TARGET) == OBJECT
              and handle == 2*r.load(node+12), "timer owner")
    for _ in range(repeats):
        request(r, False)
    v.require(r.load(COUNT) == before+1 and not r.load(GATE) and r.load(HANDLE) == handle
              and r.load(DEFER) == int(bool(repeats)) and r.load(ACTIVE+4) == node
              and r.load(node+20) == due, "single original deadline")
    return due


def tick(r, post=False):
    calls = [(DISPATCH, (TASK, OBJECT, EVENT, 0, 0), 0)] if post else []
    r.store(CURRENT+4, 1)
    r.store(0x44d0, 1)
    try:
        Replay.call(r, PERIODIC, (), None, *calls, limit=3000)
    finally:
        r.store(CURRENT+4, 0)
        r.store(0x44d0, 0)


def trial(r, offset, repeats):
    prepare(r)
    due = arm(r)
    for i in range(11):
        if i == offset:
            for _ in range(repeats):
                request(r, False)
        v.require(r.load(ACTIVE) != ACTIVE and r.load(COUNT) == 1 and not r.load(GATE)
                  and r.load(DEFER) == int(i >= offset and repeats > 0), "before expiry")
        tick(r, bool(repeats) and i == 10)
    v.require(r.load(CLOCK) == due and r.load(GATE) == 1 and not r.load(DEFER)
              and r.load(ACTIVE) == ACTIVE and not r.load(COUNT), "released exactly once")
    previous = r.load(HANDLE)
    v.require(arm(r) == due+110 and r.load(HANDLE) != previous, "new opportunity")


def capacity(r, occupied):
    prepare(r)
    if occupied < 0:
        r.store(POOL, 1)
    for i in range(occupied):
        Replay.call(r, ALLOC, (500, EXPIRE, EXPIRE, OBJECT), None, limit=4000)
    free = r.load(FREE+4)
    v.require(r.load(COUNT) == max(occupied, 0) and (free == FREE) == (occupied == 50),
              "pool occupancy")
    if occupied in (-1, 50):
        result = 23 if occupied < 0 else 5
        request(r, True, result)
        v.require(r.load(HANDLE) == result and not r.load(GATE) and r.load(FREE+4) == free,
                  "asserted registration")
    else:
        arm(r)
        for _ in range(11):
            tick(r)
        v.require(r.load(COUNT) == occupied and r.load(GATE) == 1, "only short timer expired")


def bypass(r, count):
    prepare(r)
    r.store(OBJECT+0x1e0, 1)
    for _ in range(count):
        request(r, True)
    v.require(not r.load(COUNT) and r.load(GATE) == 1 and not r.load(DEFER),
              "immediate processing without a timer")
    r.store(OBJECT+0x1e0, 0)
    arm(r)


def exercise(r):
    trial(r, 10, 4)


def sweep(rom):
    for offset in range(11):
        for repeats in (0, 1, 2, 16):
            trial(Replay(rom), offset, repeats)
            print("PASS: resource", offset, repeats, "posts", int(bool(repeats)))
    for count in (1, 2, 16):
        bypass(Replay(rom), count)
        print("PASS: resource bypass", count)
    for occupied in (-1, 0, 1, 25, 49, 50):
        capacity(Replay(rom), occupied)
        print("PASS: timer capacity", occupied)


if __name__ == "__main__":
    run("v710", exercise, [], "64 resource timer expiries after four requests on the last tick")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
