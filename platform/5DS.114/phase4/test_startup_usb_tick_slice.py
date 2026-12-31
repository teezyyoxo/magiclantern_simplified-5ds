# SPDX-License-Identifier: GPL-2.0-or-later
"""V233. Service the stock timer routine with equal-priority tasks ready."""
from test_startup_clocked import HEAD, TIMER
from test_startup_queue import NATIVE
from test_startup_registration import WAIT
from test_startup_usb_tick_return import (CLIENT, CURRENT, MANAGER, Replay, irq_return, order, pair)
from test_usb_replay import run, v

TICK = 0x80001bbf
SLEEP = 0xfe3f4500


def timing(r):
    pair(r)
    r.code.extend([*TIMER, *NATIVE, *WAIT, (0x2f64, 0x2f84)])
    r.store(HEAD, 0)
    r.store(HEAD+4, 0)


def tick(r, ms, *calls):
    r.store(CURRENT+4, 1)
    Replay.call(r, TICK, divmod(ms*1000000, 1000000000), None, *calls)
    r.store(CURRENT+4, 0)


def exercise(r):
    timing(r)
    for ms in (1, 20, 10000, 15000, 180000):
        tick(r, ms)
        irq_return(r, MANAGER)
        order(r, MANAGER, CLIENT)
        v.require(not r.load(HEAD), "empty timer list")


if __name__ == "__main__":
    run("v233", exercise, [], "320 timer service calls on an empty list with two tasks ready")
