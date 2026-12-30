# SPDX-License-Identifier: GPL-2.0-or-later
"""V116. Check what a second enable sees after command 22 or its wait fails."""
from test_services import Replay
from test_startup_usb_client_start import (DRIVER, LOG, OUT, REPORT, WAIT, configure, post)
from test_startup_usb_dispatch import FREE
from test_usb_replay import run, v

START = 0xfe49d738
TRACE = (LOG, (0, 1), 0)


def exercise(r):
    for reject in (False, True):
        for timeout in (False, True):
            configure(r)
            r.store(DRIVER+48, OUT+512)
            r.code.append((0xfe49ce90, 0xfe49cebc))
            alloc, send = post(r, 22)
            calls = [TRACE, alloc]
            if reject:
                calls.extend([(send[0], send[1], 1), (LOG, (0, 6), 0), (FREE, (OUT,), 0)])
            else:
                calls.append(send)
            calls.append((WAIT[0], WAIT[1], 9 if timeout else 0))
            if timeout:
                calls.append((REPORT, (None, None, 0x166), 0))
            Replay.call(r, START+1, (), None, *calls)
            v.require(r.load(OUT) == 22 and r.load(DRIVER+8) == 1, "active after first call")
            Replay.call(r, START+1, (), None, TRACE)
            v.require(r.load(DRIVER+8) == 1, "no second post")


if __name__ == "__main__":
    run("v116", exercise, [], "256 enable pairs with 128 rejected sends and 128 wait timeouts")
