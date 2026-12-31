# SPDX-License-Identifier: GPL-2.0-or-later
"""V261. Trace kind 12 from register reads to the stored status word."""
from test_services import Replay
from test_startup_usb_handoff_dispatch import DONE, NEXT, SELECT, idle, read, sample, until
from test_usb_replay import run, v

SET, GET, WORD = 0xfe49df18, 0xfe49df1e, 0xa9d4


def exercise(r):
    for low, high in ((0x1234, 0x5678), (0, 0)):
        read(r, 12, 0xa5, low, high)
        r.code.append((SET, GET+6))
        r.store(WORD, 0xcccccccc)
        until(r, SELECT+1, NEXT, sample(29, 0))
        expected = (high << 16) | low
        v.require(r.load(WORD) == expected and r.load(DONE+8) == 1, "status only")
        idle(r)
        Replay.call(r, GET+1, (), expected)


if __name__ == "__main__":
    run("v261", exercise, [], "128 kind 12 replies publishing two distinct status words")
