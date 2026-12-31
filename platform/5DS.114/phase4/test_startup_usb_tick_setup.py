# SPDX-License-Identifier: GPL-2.0-or-later
"""V239. Follow the first selected task when the lock waiter outranks both tasks."""
from test_startup_usb_priority_ties import SWITCH
from test_startup_usb_tick_delay import CLIENT, MANAGER, PEER, order, released, waiting
from test_startup_usb_tick_late import BEFORE, CURRENT, SAVED, segment, state
from test_usb_replay import run, v


def preempt(r):
    client = waiting(r, 24)
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    segment(r, BEFORE+1, SWITCH, [])
    released(r)
    order(r, PEER, priority=24)
    order(r, MANAGER, CLIENT)
    v.require(r.load(CURRENT) == PEER and state(r) == (0, 0, 0, 0) and
              not r.load(SAVED), "waiter selected before publication")
    return client, r.cpu.context_save()


def exercise(r):
    preempt(r)


if __name__ == "__main__":
    run("v239", exercise, [], "64 preemptions inside release with the selector still zero")
