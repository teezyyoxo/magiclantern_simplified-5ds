# SPDX-License-Identifier: GPL-2.0-or-later
"""V167. Check stage retries after the final pending bit clears."""
from test_startup_usb_boot_delivery import LOG
from test_startup_usb_boot_late import (ERROR, FILE, POST_STAGE, SEQ, TRACE, USB, notify,
                                        setup, signal, state)
from test_usb_replay import run, v


def exercise(r):
    setup(r)
    for final in (FILE, USB):
        for result in (0, 9):
            r.store(SEQ+32, final)
            calls = [*notify(final), (*POST_STAGE[:2], result)]
            if result:
                calls.append((LOG, (0, 22, None, result), 0))
            signal(r, final, result, calls)
            v.require(not r.load(SEQ+32) and r.load(SEQ+28) == 4, "mask after send")
            for bit in (USB, FILE):
                signal(r, bit, 3, [TRACE, ERROR])
            v.require(not r.load(SEQ+32) and state(r) == (0, 0, 0, 0), "no automatic repost")


if __name__ == "__main__":
    run("v167", exercise, [], "256 stage post outcomes and 512 repeat checks before dispatch")
