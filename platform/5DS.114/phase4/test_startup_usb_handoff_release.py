# SPDX-License-Identifier: GPL-2.0-or-later
"""V255. Follow the actual completion give back to the dispatch loop."""
from test_startup_usb_dispatch import NEXT
from test_startup_usb_handoff_decode import (CLIENT, CURRENT, HEAD, Q, RECORD, WORKER, order)
from test_startup_usb_handoff_enable import COMPLETE, DONE, QUEUE, REPLY, install, until
from test_usb_replay import run, v


def finish(r, reply=0, result=0):
    install(r, reply, result)
    until(r, COMPLETE+1, NEXT)
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(RECORD+36) == 1
              and not r.load(HEAD) and not r.load(DONE) and r.load(DONE+8) == 1
              and r.load(QUEUE+16) == (0x1000a if reply else 10), "new completion available")


def exercise(r):
    for reply in (0, REPLY):
        for result in (0, 5):
            finish(r, reply, result)


if __name__ == "__main__":
    run("v255", exercise, [], "256 worker completions leaving one token across registration and scan controls")
