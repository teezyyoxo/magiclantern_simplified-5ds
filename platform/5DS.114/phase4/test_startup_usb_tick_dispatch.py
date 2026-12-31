# SPDX-License-Identifier: GPL-2.0-or-later
"""V235. Service a manager sleep with its equal-priority client running."""
from test_startup_usb_tick_rotate import CLIENT, CURRENT, HEAD, MANAGER, order, sleep, timing
from test_startup_usb_tick_slice import irq_return, tick
from test_usb_replay import run, v

REARM = 0x80006f3c


def expired(r, ms=20):
    timing(r)
    saved = sleep(r, ms)
    tick(r, ms-1, (REARM, divmod(ms*1000000, 1000000000), 0))
    order(r, CLIENT)
    v.require(r.load(HEAD) == MANAGER+40, "early tick")
    tick(r, ms)
    order(r, CLIENT, MANAGER)
    v.require(not r.load(HEAD) and r.load(CURRENT) == CLIENT, "manager ready at tail")
    return saved


def exercise(r):
    expired(r)
    irq_return(r, CLIENT)
    order(r, CLIENT, MANAGER)


if __name__ == "__main__":
    run("v235", exercise, [], "64 active timer deadlines and 64 delayed manager wakeups")
