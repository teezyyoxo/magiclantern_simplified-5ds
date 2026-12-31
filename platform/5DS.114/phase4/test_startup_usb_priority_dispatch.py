# SPDX-License-Identifier: GPL-2.0-or-later
"""V214. Rotate the same two tasks just after the selector store."""
from test_startup_usb_priority_change import (BEFORE, SAVED,
                                              decode, deliver, enable, segment, setup, state)
from test_startup_usb_priority_window import rotate
from test_startup_usb_source_lock import MIDDLE, RELEASE
from test_usb_replay import run, v


def exercise(r):
    saved = setup(r)
    deliver(r)
    segment(r, BEFORE+1, MIDDLE, [RELEASE])
    v.require(state(r) == (2, 0, 0, 0), "selector alone")
    rotate(r, 25)
    decode(r, saved)
    enable(r)
    v.require(state(r) == (2, 2, 2, 0) and not r.load(SAVED), "enabled before timer")


if __name__ == "__main__":
    run("v214", exercise, [], "64 equal priority rotations between selector and mode publication")
