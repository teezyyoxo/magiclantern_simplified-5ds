# SPDX-License-Identifier: GPL-2.0-or-later
"""V198. Change manager state during the message 8 sleep and observe reposts."""
from test_startup_usb_recovery_timer import (DATA, FIRST, LOG, MANAGER, SAVED, Replay,
                                             delivery, manager, state)
from test_usb_replay import run, v

HANDLER = 0xfe2b56c7
RECEIVED = DATA+64


def exercise(r):
    manager(r)
    r.code.append((HANDLER-1, 0xfe2b5714))
    r.store(MANAGER+16, 0)
    r.store(RECEIVED, 0)
    for before, after in ((1, 2), (2, 1), (2, 2), (1, 1)):
        r.store(MANAGER+12, before)
        r.store(FIRST, 0)

        def sleep(delay):
            v.require(r.load(MANAGER+12) == before and not r.load(FIRST), "before delay")
            r.store(MANAGER+12, after)
            return 0

        tail = delivery(r) if after == 2 else []
        Replay.call(r, HANDLER, (MANAGER, RECEIVED, 24), 70,
                    (LOG, (51, 1), 0), (0xfe3d7608, (0, 2), 1),
                    (LOG, (51, 3), 0), (0xfe3f4500, (100,), sleep), *tail)
        v.require(r.load(FIRST) == (MANAGER if after == 2 else 0)
                  and r.load(MANAGER+12) == after and state(r) == (2, 2, 2, 0)
                  and r.load(SAVED) == 76, "post-sleep state determines repost")


if __name__ == "__main__":
    run("v198", exercise, [], "256 message 8 decisions with 128 changes of state during the sleep")
