# SPDX-License-Identifier: GPL-2.0-or-later
"""V216. Reproduce the sixth open with two distinct driver records."""
from test_startup_usb_pair_handles import (DRIVER, SLOTS, USB, DECODE, INFO, allocate, row,
                                           segment, supply)
from test_startup_usb_recovery_decision import (CLIENT, COMPLETE, DRIVER as OTHER, FRESH, RECORD,
                                                attach, row as alternate)
from test_startup_usb_recovery_drain import NEW
from test_startup_usb_selector_store import seed, state
from test_usb_replay import run, v


def switch(r):
    attach(r)
    r.code.extend(SLOTS)
    r.cpu.mem_write(USB, bytes(r.cpu.mem_read(0xfea01064, 48)))
    r.store(DRIVER+60, USB)
    r.store(DRIVER+68, 0)
    seed(r, (2, 2, 2, 2))
    v.require(not r.load(DRIVER+8) and r.load(RECORD+32) == FRESH, "before USB open")


SHUT = 0xfe324536


def mixed(r):
    switch(r)
    supply(r, 2)
    calls = allocate(r, NEW, 100)
    calls[4:7] = [INFO, INFO]
    segment(r, DECODE+1, SHUT, calls)
    for handle, obj, read in ((USB, NEW, row), (OTHER, FRESH, alternate)):
        v.require(r.load(obj+64) == handle and r.load(handle+4) == COMPLETE
                  and read(r, 1) == read(r, 2) == (CLIENT, obj, obj+40), "independent rows")
    v.require(state(r) == (2, 2, 2, 2) and r.load(RECORD+32) == NEW
              and not r.load(DRIVER+8), "rows before alternate shutdown")


def exercise(r):
    mixed(r)


if __name__ == "__main__":
    run("v216", exercise, [], "64 USB opens over an alternate client with four installed event rows")
