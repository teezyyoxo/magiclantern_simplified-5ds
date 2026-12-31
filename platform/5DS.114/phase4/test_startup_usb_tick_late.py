# SPDX-License-Identifier: GPL-2.0-or-later
"""V237. Execute the driver lock release with the client ready behind the manager."""
from test_startup_registration import WAIT
from test_startup_usb_priority_change import (BEFORE, CLIENT, CURRENT, MANAGER, SAVED, STOP,
                                              decode, deliver, enable, order, segment, setup, state)
from test_startup_usb_priority_post import NOTE, NOTIFY, RELEASE, timer
from test_startup_usb_priority_return import block
from test_usb_replay import run, v

POOL = 0x10a000
LOCK = POOL+34*24
GIVE = RELEASE[0]
TAKE = 0xfe3f44e0


def semaphore(r, value=0):
    r.code.extend(WAIT)
    r.store(0x5d38, POOL)
    r.store(0x46b4, 35)
    r.cpu.mem_write(LOCK, bytes(24))
    r.store(LOCK+8, value)
    r.store(LOCK+12, 1)


def finish(r):
    segment(r, BEFORE+1, STOP, [NOTE, NOTIFY, timer(76)])
    v.require(r.load(CURRENT) == MANAGER and state(r) == (2, 2, 2, 0)
              and r.load(SAVED) == 76, "publication and timer")


def exercise(r):
    saved = setup(r)
    deliver(r)
    semaphore(r)
    finish(r)
    order(r, MANAGER, CLIENT)
    v.require(r.load(LOCK+8) == 1 and not r.load(LOCK), "released to pool")
    r.code.remove((TAKE, TAKE+4))
    block(r)
    decode(r, saved)
    enable(r)


if __name__ == "__main__":
    run("v237", exercise, [], "64 driver lock releases with no competing waiter")
