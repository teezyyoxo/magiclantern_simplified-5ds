# SPDX-License-Identifier: GPL-2.0-or-later
"""V268. Follow the successful command 27 wait into the client's own queue."""
from test_startup_usb_client_queue import LOOP, posted
from test_startup_usb_handoff_empty import Q, order
from test_startup_usb_handoff_return import (CLIENT, CURRENT, DONE, OUT, RETURN27, WORKER,
                                             returned, state, until)
from test_startup_usb_handoff_timing import RECORD
from test_usb_replay import run, v

CLOSE = 0x385640


def close(r):
    worker = returned(r)
    batch = posted(r, CLOSE, 3)
    until(r, RETURN27+1, LOOP, *batch[:3], batch[-1])
    order(r, CLIENT, WORKER)
    v.require(r.load(CURRENT) == CLIENT and r.load(OUT) == 27 and r.load(Q+16) == 0x10010
              and r.load(CLOSE) == 3 and not r.load(DONE+8) and state(r) == (2, 2, 1, 0)
              and [r.load(RECORD+i) for i in (36, 44, 48)] == [1, 1, 1], "close queued")
    return worker


def exercise(r):
    close(r)


if __name__ == "__main__":
    run("v268", exercise, [], "64 client generated close packets queued before command 27 dispatch")
