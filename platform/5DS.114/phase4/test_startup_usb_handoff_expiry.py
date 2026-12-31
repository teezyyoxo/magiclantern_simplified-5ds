# SPDX-License-Identifier: GPL-2.0-or-later
"""V266. Execute packet 10 up to the request for command 27."""
from test_startup_usb_gate_review import LOG, state
from test_startup_usb_handoff_timing import (DECODE, DONE, QUEUE, RECORD, WORKER,
                                             client_receive, until)
from test_usb_replay import run, v

REQUEST = 0xfe49dd00


def request(r):
    worker = client_receive(r)
    r.code.extend([(0xfe57289e, 0xfe5728c2), (0xfe310cde, 0xfe310d0c), (REQUEST, 0xfe49dd32)])
    until(r, DECODE+1, REQUEST, (LOG, (50, 3), 0))
    v.require(state(r) == (2, 2, 2, 0) and r.load(QUEUE) == WORKER and r.load(DONE+8) == 1
              and r.load(RECORD+36) == 1, "command 27 selected")
    return worker


def exercise(r):
    request(r)


if __name__ == "__main__":
    run("v266", exercise, [], "64 packet 10 decisions requesting command 27 with one prior signal")
