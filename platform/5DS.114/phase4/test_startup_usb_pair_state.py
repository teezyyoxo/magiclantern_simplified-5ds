# SPDX-License-Identifier: GPL-2.0-or-later
"""V149. Compare the delayed reuse branch with the normal replacement open."""
from test_startup_usb_driver_cycle import EVENT
from test_startup_usb_pair_handles import (BLOCK, DECODE, DRIVER, FRESH, INFO, LOOP, RECORD,
                                           build, prepare_usb, row, segment, supply)
from test_usb_replay import run, v

SLEEP = (0xfe3f4500, (200,), 0)


def exercise(r):
    for word in (0, 1, 2):
        prepare_usb(r)
        build(r, BLOCK)
        r.store(RECORD+40, word)
        if word == 1:
            supply(r, 2)
            segment(r, DECODE+1, LOOP, [EVENT, SLEEP, INFO])
            v.require(r.load(RECORD+32) == BLOCK and r.load(RECORD+92) == 90
                      and r.load(DRIVER+8) == 1 and row(r, 1)[1] == BLOCK
                      and not r.load(RECORD+40), "reuse then clear")
        else:
            build(r, FRESH, 100)
            v.require(r.load(RECORD+92) == 190 and r.load(RECORD+40) == word, "replace")


if __name__ == "__main__":
    run("v149", exercise, [], "192 second opens including 64 delayed reuses of the original object")
