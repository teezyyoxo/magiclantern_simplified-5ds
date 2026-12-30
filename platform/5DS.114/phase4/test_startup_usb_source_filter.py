# SPDX-License-Identifier: GPL-2.0-or-later
"""V175. Resolve the two early configuration decisions before USB selection."""
from test_startup_usb_source_action import (CONFIG, DECIDE, INFO, LOG, PREPARE, ROW, Replay,
                                            prepare, state)
from test_usb_replay import run, v


def pair(r, index, first, second):
    r.store(ROW+132, index)
    r.store(ROW+48+4*index, first)
    r.store(ROW+36+4*index, second)


def decide(r, result, *tail, request=0, context=65):
    Replay.call(r, DECIDE+1, (request, context), result, *tail)


def exercise(r):
    prepare(r)
    pair(r, 1, 1, 1)
    before = state(r)
    for flags in (0, 16, 32, 48):
        for mode in (0, 3, 4, 5, 6, 7, 8, 9):
            r.store(CONFIG+80, flags)
            r.store(CONFIG+108, mode)
            skip = bool(flags & 16) or mode in (4, 6, 7, 8)
            tail = INFO if skip else (PREPARE, (65,), 0)
            decide(r, int(skip), (LOG, (51, 1, None, 1, 1), 0), tail)
            v.require(state(r) == before, "decision before publication")


if __name__ == "__main__":
    run("v175", exercise, [], "2048 configuration decisions including 1664 early returns")
