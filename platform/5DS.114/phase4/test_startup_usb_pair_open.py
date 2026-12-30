# SPDX-License-Identifier: GPL-2.0-or-later
"""V141. Give two consecutive USB opens distinct objects and service handles."""
from test_startup_usb_client_gate import (BLOCK, DECODE, LOOP, OWNER, RECORD, TEMPLATE, segment,
                                          supply)
from test_startup_usb_client_start import DRIVER, LOG, enable
from test_startup_usb_resume_sources import CALLBACKS, slots
from test_startup_usb_selector_switch import FRESH, constructor
from test_usb_replay import run, v

FIRST, SECOND = (42, 92, 96, 94), (42, 192, 196, 194)


def handles(r, obj):
    return tuple(r.load(obj+i) for i in (64, 68, 72, 76))


def allocate(r, obj, shift):
    def translate(x):
        return x+shift if isinstance(x, int) and x in (90, 92, 94, 96) else x
    return [(pc, tuple(translate(x) for x in args), translate(result))
            for pc, args, result in constructor(r, obj)]


def pair(r):
    enable(r)
    r.store(OWNER, 1)
    r.store(RECORD, 0)
    r.store(RECORD+44, 0)
    r.store(RECORD+48, 0)
    r.store(RECORD+60, 1)
    v.require(handles(r, BLOCK) == FIRST and r.load(RECORD+92) == 90, "first handles")
    supply(r, 2)
    segment(r, DECODE+1, LOOP, [*allocate(r, FRESH, 100), (LOG, (0, 1), 0)])
    v.require(handles(r, BLOCK) == FIRST and handles(r, FRESH) == SECOND
              and r.load(RECORD+92) == 190 and r.load(OWNER-16) == r.load(RECORD+32) == FRESH
              and r.load(DRIVER+8) == 1 and slots(r) == CALLBACKS
              and r.load(BLOCK+80) == r.load(FRESH+80) == r.load(TEMPLATE+80), "replacement")


def exercise(r):
    for number, dest in ((10, 0xfe57289e), (11, 0xfe5728c2)):
        pair(r)
        supply(r, number)
        segment(r, DECODE+1, dest, [])


if __name__ == "__main__":
    run("v141", exercise, [], "128 duplicate opens with distinct service sets and 128 accepted follow ups")
