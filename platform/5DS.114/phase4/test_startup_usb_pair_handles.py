# SPDX-License-Identifier: GPL-2.0-or-later
"""V144. Observe registration on the same driver object across duplicate opens."""
from test_startup_usb_client_gate import OWNER
from test_startup_usb_client_open import ENABLE, OPEN, TABLE, prepare
from test_startup_usb_client_start import BUILDER, LOG, WAIT, post
from test_startup_usb_pair_open import (BLOCK, DECODE, DRIVER, FRESH, LOOP, RECORD, allocate,
                                        segment, supply)
from test_usb_replay import run, v

USB, TYPES = BLOCK+1536, (1, 2)
INFO = (LOG, (0, 1), 0)
SLOTS = [(0xfe49b7f6, 0xfe49b8e4), (0xfe49c54e, 0xfe49c562)]


def prepare_usb(r):
    prepare(r)
    r.code.extend([*SLOTS, *BUILDER, (OPEN, 0xfe5722a6), (ENABLE, 0xfe310d94),
                   (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30), (0xfe49d7cc, 0xfe49d7fe),
                   (0xfe49d83a, 0xfe49d86c), (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680),
                   (0xfe31117e, 0xfe31120c), (0xfe49d738, 0xfe49d782)])
    for off, val in ((8, 0), (20, 71), (24, 72), (44, 0), (60, USB), (68, 0)):
        r.store(DRIVER+off, val)
    r.cpu.mem_write(USB, bytes(r.cpu.mem_read(0xfea01064, 48)))
    for off, val in ((0, 2), (4, 0), (8, 0), (12, 0), (16, 1)):
        r.store(TABLE+off, val)
    r.store(OWNER, 1)
    r.store(OWNER+12, 83)
    for off in (0, 44, 48, 60):
        r.store(RECORD+off, 0)


def row(r, kind):
    return tuple(r.load(USB+12+kind*12+i) for i in (0, 4, 8))


def build(r, obj, shift=0):
    supply(r, 2)
    calls = allocate(r, obj, shift)
    calls[4:7] = [INFO, INFO]
    calls.append(INFO)
    if not r.load(DRIVER+8):
        calls.extend([*post(r, 22), WAIT])
    segment(r, DECODE+1, LOOP, calls)
    v.require(r.load(RECORD+32) == obj and r.load(obj+64) == USB
              and r.load(USB+4) == 0xfe5720c1 and not r.load(USB+8)
              and all(row(r, i) == (0xfe5720e3, obj, obj+40) for i in TYPES), "registered owner")


def exercise(r):
    prepare_usb(r)
    initial = row(r, 0)
    build(r, BLOCK)
    build(r, FRESH, 100)
    v.require(row(r, 0) == initial and r.load(BLOCK+64) == r.load(FRESH+64), "shared driver")


if __name__ == "__main__":
    run("v144", exercise, [], "128 client opens and 256 driver row installations")
