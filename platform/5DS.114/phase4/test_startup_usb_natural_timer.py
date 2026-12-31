# SPDX-License-Identifier: GPL-2.0-or-later
"""V274. Execute the stop marker store and the second completion."""
from test_startup_usb_natural_ready import (CLIENT, CURRENT, DONE, MARKER, NEXT, STOP23,
                                            WORKER, order, stop, until)
from test_startup_usb_gate_review import HEAD
from test_usb_replay import run, v

RELEASE = 0xfe52a552


def stopped(r, result=0):
    client = stop(r)
    r.code.append((0xfe49df0c, 0xfe49df18))
    r.store(MARKER, 0)
    until(r, STOP23+1, NEXT, (RELEASE, (49,), result))
    order(r, WORKER, CLIENT)
    v.require(r.load(CURRENT) == WORKER and r.load(MARKER) == 1 and not r.load(DONE)
              and r.load(DONE+8) == 1 and r.load(HEAD) == CLIENT+40, "stop token")
    return client


def exercise(r):
    for result in (0, 5):
        stopped(r, result)


if __name__ == "__main__":
    run("v274", exercise, [], "128 stop handler returns leaving a second signal with the client already ready")
