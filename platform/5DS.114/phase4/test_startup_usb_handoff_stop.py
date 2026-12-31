# SPDX-License-Identifier: GPL-2.0-or-later
"""V262. Follow reply 13 to the registered second client callback."""
from test_startup_usb_handoff_decode import DRIVER, RECORD
from test_startup_usb_handoff_dispatch import DONE, NEXT, SELECT, idle, read, sample, until
from test_startup_usb_handoff_post import ERROR, LOG
from test_usb_replay import run, v

SECOND = 0xfe572108


def exercise(r):
    read(r, 13)
    v.require(r.load(DRIVER+80) == SECOND+1, "second callback")
    r.code.extend([(0xfe49d0f2, 0xfe49d116), (SECOND, SECOND+18)])
    for offset, value in ((44, 7), (60, 3), (64, 5)):
        r.store(RECORD+offset, value)
    until(r, SELECT+1, NEXT, (LOG, (49, 1), 0), (ERROR, (50, 3), 0), sample(29, 0))
    v.require([r.load(RECORD+i) for i in (36, 44, 60, 64)] == [1, 0, 0, 5]
              and r.load(DONE+8) == 1, "callback fields")
    idle(r)


if __name__ == "__main__":
    run("v262", exercise, [], "64 kind 13 callbacks clearing the two client fields without a new message")
