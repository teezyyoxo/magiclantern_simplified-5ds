# SPDX-License-Identifier: GPL-2.0-or-later
"""V284. Inspect the command 22 give with and without queued worker work."""
from test_startup_usb_handoff_release import CURRENT, NEXT, WORKER, order
from test_startup_usb_natural_repeat import (CLIENT, COMPLETE, DONE, HEAD, QUEUE, RECORD,
                                            enable, scan, timely, until)
from test_usb_replay import run, v


def wake(r):
    until(r, COMPLETE+1, NEXT)
    order(r, WORKER, CLIENT)
    v.require(r.load(CURRENT) == WORKER and not r.load(DONE) and not r.load(DONE+8)
              and r.load(HEAD) == CLIENT+40 and not r.load(RECORD+36), "client ready")


def direct(r, reply=False):
    client = scan(r, enable(r, timely(r)), reply)
    wake(r)
    return client


def exercise(r):
    for reply in (False, True):
        direct(r, reply)
        v.require(r.load(QUEUE+16) == (0x1000a if reply else 10), "ring unaffected")


if __name__ == "__main__":
    run("v284", exercise, [], "128 direct command 22 wakes with no spare token before client dispatch")
