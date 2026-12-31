# SPDX-License-Identifier: GPL-2.0-or-later
"""V238. Check the order when driver release also wakes a waiting task."""
from test_startup_usb_priority_ties import DRIVER as PEER
from test_startup_usb_tick_late import (CLIENT, LOCK, MANAGER, deliver, finish, order,
                                        semaphore, setup)
from test_usb_replay import run, v


def waiting(r, priority):
    saved = setup(r)
    deliver(r)
    semaphore(r)
    for addr, value in ((LOCK, PEER), (LOCK+4, PEER), (LOCK+8, 0xffffffff),
                        (PEER+8, priority), (PEER+48, PEER), (PEER+72, 0x100), (PEER+20, LOCK)):
        r.store(addr, value)
    return saved


def released(r):
    v.require(not any(r.load(LOCK+i) for i in (0, 4, 8)) and
              not r.cpu.mem_read(PEER+73, 1)[0], "release wakes waiting peer")


def exercise(r):
    for priority in (25, 26):
        waiting(r, priority)
        finish(r)
        released(r)
        if priority == 25:
            order(r, MANAGER, CLIENT, PEER)
        else:
            order(r, MANAGER, CLIENT)
            order(r, PEER, priority=26)


if __name__ == "__main__":
    run("v238", exercise, [], "128 driver releases with an equal or lower priority waiter")
