# SPDX-License-Identifier: GPL-2.0-or-later
"""V193. Compare the callbacks when a second alternate open is delivered."""
from test_startup_usb_client_gate import BLOCK, DECODE, LOOP, supply
from test_startup_usb_recovery_decision import (CLIENT, COMPLETE, DRIVER, ENTER, FRESH,
                                                LOG, RECORD, attach, constructor, row, segment, state)
from test_usb_replay import run, v

NEW = BLOCK+1792


def exercise(r):
    attach(r)
    previous = row(r, 2)
    supply(r, 2)
    calls = constructor(r, NEW)
    segment(r, DECODE+1, LOOP, [*calls[:4], (LOG, (49, 1, None, None, 1), 0),
                                (LOG, (49, 1, None, None, 2), 0), *calls[7:],
                                (LOG, (49, 1), 0), ENTER, (0xfe3f3daa, (7,), 0)])
    v.require(previous == (CLIENT, FRESH, FRESH+40)
              and row(r, 1) == row(r, 2) == (CLIENT, NEW, NEW+40)
              and r.load(NEW+64) == r.load(FRESH+64) == DRIVER and r.load(RECORD+32) == NEW
              and r.load(DRIVER+4) == COMPLETE and state(r) == (1, 1, 0, 2), "replaced rows")


if __name__ == "__main__":
    run("v193", exercise, [], "64 alternate reopenings with replacement of both callback contexts")
