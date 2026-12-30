# SPDX-License-Identifier: GPL-2.0-or-later
"""V115. Compare reopening while the USB driver is retained or inactive."""
from test_startup_usb_client_gate import LOOP, OWNER, TRACE, copy
from test_startup_usb_client_start import DRIVER, LOG, WAIT, post
from test_startup_usb_resume_sources import CALLBACKS, TEMPLATE, slots
from test_startup_usb_selector_client import BLOCK, DECODE, RECORD, receive, retire, segment
from test_startup_usb_selector_store import state
from test_usb_replay import run, v

FRESH = BLOCK+768


def constructor(r, obj=FRESH):
    return [(0xfe3f43d8, (None, 0), 90), (0xfe3f43c8, (90, 1), 0),
            (0xfe3f4508, (84,), obj), (0xfe3f44e8, (obj, TEMPLATE, 84), copy(r)),
            *((0xfe49b862, (42, n, 0xfe5720e3, obj+40, obj), 0) for n in (1, 2)),
            (0xfe49b7f6, (42, 0xfe5720c1, 0), 0), (0xfe326e3c, (), 92),
            (0xfe326c98, (), 0), (0xfe326568, (1,), 94), (0xfe306238, (92,), 96),
            (0xfe326fce, (92, 0xfe5720a3, 0), 0), (0xfe2e4272, (OWNER-16, 0), 0), TRACE]


def reopen(r, inactive):
    retire(r, 2)
    v.require(r.load(DRIVER+8) == 1 and state(r) == (2, 0, 2, 0), "driver retained")
    if inactive:
        r.store(DRIVER+8, 0)
    receive(r, 2)
    calls = [*constructor(r), (LOG, (0, 1), 0)]
    if inactive:
        calls.extend([*post(r, 22), WAIT])
    segment(r, DECODE+1, LOOP, calls)
    v.require(state(r) == (2, 2, 2, 0) and slots(r) == CALLBACKS
              and r.load(RECORD+32) == r.load(OWNER-16) == FRESH
              and r.load(FRESH+80) == r.load(TEMPLATE+80)
              and r.load(BLOCK+80) == 0xa5a5a5a5, "fresh object")


def exercise(r):
    reopen(r, False)
    reopen(r, True)


if __name__ == "__main__":
    run("v115", exercise, [], "128 reconstructed clients with 64 additional command 22 waits")
