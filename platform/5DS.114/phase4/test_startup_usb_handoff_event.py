# SPDX-License-Identifier: GPL-2.0-or-later
"""V260. Hold the reply pending through unsuccessful worker polls."""
from test_startup_usb_handoff_dispatch import NEXT, REPLY, SELECT, idle, read, sample, until
from test_usb_replay import run


def exercise(r):
    for misses in ((), (0,), (0, 0x4000, 0, 0x4000)):
        read(r, polls=(*misses, REPLY))
        until(r, SELECT+1, NEXT, sample(29, 0))
        idle(r)


if __name__ == "__main__":
    run("v260", exercise, [], "192 poll sequences with zero, one or four misses before acknowledgement")
