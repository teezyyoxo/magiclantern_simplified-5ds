# SPDX-License-Identifier: GPL-2.0-or-later
"""V118. Test ownership when the enable scan also posts a reply notice."""
from test_startup_usb_enable_scan import (DRIVER, LOG, OUT, REPLY, TRACE, dispatch, pending,
                                         post, scan)
from test_startup_usb_dispatch import FREE
from test_usb_replay import run, v


def notice(r, reject=False, initial=0):
    pending(r)
    before, after = scan(initial, REPLY)
    # The dispatcher has already released its 12-byte command at this point.
    # The allocation service returns the same address to the notification.
    alloc, send = post(r, 21)
    calls = [*before, TRACE, alloc]
    if reject:
        calls.extend([(send[0], send[1], 1), (LOG, (0, 6), 0), (FREE, (OUT,), 0)])
    else:
        calls.append(send)
    dispatch(r, 22, [*calls, *after])
    v.require(r.load(OUT) == 21 and r.load(DRIVER+28) == 7, "notice before enable signal")


def exercise(r):
    for first in (0, REPLY):
        for reject in (False, True):
            notice(r, reject, first)


if __name__ == "__main__":
    run("v118", exercise, [], "256 notice attempts and 256 enable signals including 128 rejected notices")
