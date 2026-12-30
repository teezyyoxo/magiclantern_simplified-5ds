# SPDX-License-Identifier: GPL-2.0-or-later
"""V166. Deliver file readiness on both sides of repeated USB startup."""
from test_startup_usb_boot_delivery import (ERROR, EVENT, FILE, INIT, POST_STAGE, Replay, SEQ,
                                             TRACE, USB, notify, setup, state)
from test_usb_replay import run, v


def signal(r, bit, result, calls):
    address, args = (INIT, ()) if bit == USB else (EVENT, (SEQ, FILE))
    Replay.call(r, address+1, args, result, *calls)


def exercise(r):
    setup(r)
    for first, last in ((FILE, USB), (USB, FILE)):
        r.store(SEQ+32, USB|FILE)
        signal(r, first, 0, notify(USB|FILE))
        signal(r, first, 3, [TRACE, ERROR])
        v.require(r.load(SEQ+32) == last, "only the other notification remains")
        signal(r, last, 0, [*notify(last), POST_STAGE])
        signal(r, last, 3, [TRACE, ERROR])
        v.require(not r.load(SEQ+32) and r.load(SEQ+28) == 4
                  and state(r) == (0, 0, 0, 0), "one post before worker turn")


if __name__ == "__main__":
    run("v166", exercise, [], "128 stage completions with 256 duplicate notifications")
