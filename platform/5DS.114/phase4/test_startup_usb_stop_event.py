# SPDX-License-Identifier: GPL-2.0-or-later
"""V155. Compare rejected stop sends and wait diagnostics on a repeat call."""
from test_services import Replay
from test_startup_usb_client_start import DRIVER, LOG, OUT, REPORT, WAIT, configure, post
from test_startup_usb_dispatch import FREE
from test_usb_replay import run, v

ENTRY = 0xfe49d782
TRACE = (LOG, (0, 1), 0)
RANGES = [(ENTRY, 0xfe49d7cc), (0xfe49df0c, 0xfe49df12), (0xfe49ce90, 0xfe49cebc)]


def stop_post(r, reject):
    alloc, send = post(r, 23)

    def result(queue, ptr):
        v.require(not r.load(DRIVER+8), "inactive before send")
        send[2](queue, ptr)
        return int(reject)

    tail = [(LOG, (0, 6), 0), (FREE, (OUT,), 0)] if reject else []
    return [alloc, (send[0], send[1], result), *tail]


def exercise(r):
    for reject in (False, True):
        for timeout in (False, True):
            configure(r)
            r.store(DRIVER+8, 1)
            r.store(DRIVER+48, OUT+512)
            r.code.extend(RANGES)
            calls = [TRACE, *stop_post(r, reject), (WAIT[0], WAIT[1], 9 if timeout else 0)]
            if timeout:
                calls.append((REPORT, (None, None, 0x18c), 0))
            Replay.call(r, ENTRY+1, (), None, *calls)
            v.require(not r.load(DRIVER+8), "inactive after first call")
            Replay.call(r, ENTRY+1, (), None, TRACE)
            v.require(not r.load(DRIVER+8), "repeat skipped")


if __name__ == "__main__":
    run("v155", exercise, [], "256 stop pairs with 128 send rejections and 128 wait diagnostics")
