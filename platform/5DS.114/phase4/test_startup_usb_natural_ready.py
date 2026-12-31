# SPDX-License-Identifier: GPL-2.0-or-later
"""V273. Check whether the ready client runs before command 23 is received."""
from test_startup_usb_natural_start import (CLIENT, CURRENT, DONE, FREE, NEXT, QUEUE,
                                            STOP_PACKET, WORKER, complete, order, until)
from test_usb_replay import run, v

STOP23, MARKER = 0xfe49d568, 0xa9c8


def stop(r):
    client = complete(r)
    until(r, NEXT+1, STOP23, (FREE, (STOP_PACKET,), 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(CURRENT) == WORKER and r.load(QUEUE+16) == 10 and not r.load(DONE+8),
              "worker takes 23 before client runs")
    return client


def exercise(r):
    stop(r)


if __name__ == "__main__":
    run("v273", exercise, [], "64 command 23 receives behind a direct command 27 wake")
