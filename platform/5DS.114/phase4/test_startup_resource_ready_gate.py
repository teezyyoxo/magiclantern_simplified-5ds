# SPDX-License-Identifier: GPL-2.0-or-later
"""V761–770. Follow a storage property through the resource timer gate."""
from pathlib import Path
import sys

from test_services import Replay
from test_startup_calculation import STORAGE
from test_startup_resource_interval import (ACTION, CLOCK, COUNT, DEFER, GATE, HANDLE, OBJECT,
                                            TASK, arm, page, prepare, tick)
from test_startup_worker import MACHINE, words
from test_usb_replay import bundle, run, v, verify_v33

PROPERTY, APPLY, RECORD = 17, 0xfe142d85, TASK+0xa00
BASE, READY = 0x80000020, OBJECT+0x144
PROPERTY_CODE = [(APPLY-1, 0xfe1441ea), (0xfe3c3812, 0xfe3c3836)]


def install(r):
    r.code.extend(PROPERTY_CODE)
    table = 0xfe9f0518+16*PROPERTY
    v.require([r.load(table+i) for i in range(0, 16, 4)] == [0, APPLY, 1, APPLY],
              "both state entries route to the same property handler")
    r.store(0x7664, r.load(0xfeeadd84))
    v.require(not r.load(0x7664), "initial storage selector")


def record(r, slot, value, middle=(), empty=False, key=None):
    key = BASE+slot if key is None else key
    r.cpu.mem_write(RECORD, words(key, RECORD+16, 0 if empty else 4, 0, value))
    before = [] if empty else [(0xfe3f4530, (0x44, 3, 0xfe14216c, slot, value), 0),
                               (0xfe440056, (OBJECT,), 0)]
    return [*before, *middle, (0xfe4661f4, (r.load(OBJECT+0x70), key), 0),
            (0xfe3f4520, (RECORD,), 0), (0xfe141a6a, (), 0)]


def trial(r, slot, value, offset, empty=False, skip=False):
    prepare(r)
    install(r)
    page(r, STORAGE)
    r.store(0x7654, MACHINE)
    for i in range(3):
        obj = STORAGE+256*i
        r.store(OBJECT+16+4*i, obj)
        r.store(obj, r.load(0xfe9f07a4))
        r.store(obj+32, 2)
        r.store(READY+4*i, 0xff)
    due = arm(r)
    prior = r.load(HANDLE)
    for _ in range(offset):
        tick(r)
    closed = offset < 11
    firing = not (closed or skip)
    calls = record(r, slot, value, [(ACTION, (OBJECT,), 0)] if firing else [],
                   empty, 0x80040001 if skip else None)
    Replay.call(r, APPLY, (OBJECT, RECORD), MACHINE, *calls)
    for i in range(3):
        written = not empty and i == slot
        v.require(r.load(READY+4*i) == (value if written else 0xff)
                  and r.load(STORAGE+256*i+32) == (int(not value & 4) if written else 2),
                  "only the addressed storage and flag word change")
    v.require(r.load(DEFER) == int(closed and not skip)
              and r.load(COUNT) == int(closed or firing)
              and (r.load(HANDLE) != prior) == firing, "gate and timer identity")
    for i in range(11 if firing else max(0, 11-offset)):
        tick(r, closed and not skip and r.load(CLOCK)+10 == due)
    v.require(not r.load(COUNT) and r.load(GATE) and not r.load(DEFER), "drained")


def exercise(r):
    trial(r, 0, 1, 10)


def sweep(rom):
    for slot in range(3):
        for value in (0, 1, 2, 4, 5, 8, 9, 0x201):
            for offset in (0, 5, 10, 11, 12):
                trial(Replay(rom), slot, value, offset)
    for offset in (10, 11):
        for skip in (False, True):
            trial(Replay(rom), 0, 1, offset, True, skip)
    print("PASS: 120 slot updates and four empty-property controls")


if __name__ == "__main__":
    run("v770", exercise, [], "64 storage property updates one tick before expiry")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
