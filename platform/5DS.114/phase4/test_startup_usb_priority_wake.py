# SPDX-License-Identifier: GPL-2.0-or-later
"""V207. Post to the blocked equal-priority client and ask DryOS to schedule."""
from test_startup_usb_priority_block import (CLIENT, CURRENT, DRIVER, HANDLE, MANAGER, OUT,
                                             POST, Q, Replay, order, wait)
from test_startup_usb_priority_ties import CHECK
from test_usb_replay import run, v

MESSAGE = 0x105200


def delivered(r, driver=False):
    saved = wait(r, driver)
    r.store(MESSAGE, 2)
    Replay.call(r, POST, (HANDLE, MESSAGE), 0)
    v.require(not r.load(Q) and not r.load(Q+12) and r.load(Q+16) == 16
              and r.load(OUT) == MESSAGE and not r.cpu.mem_read(CLIENT+73, 1)[0],
              "direct delivery")
    order(r, MANAGER, *([DRIVER] if driver else []), CLIENT)
    return saved


def exercise(r):
    for driver in (False, True):
        delivered(r, driver)
        for _ in range(4):
            Replay.call(r, CHECK, (), None)
            v.require(r.load(CURRENT) == MANAGER and r.load(OUT) == MESSAGE, "manager retained")


if __name__ == "__main__":
    run("v207", exercise, [], "128 direct client deliveries with 512 scheduler checks after wake")
