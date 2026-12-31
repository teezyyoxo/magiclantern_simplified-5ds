# SPDX-License-Identifier: GPL-2.0-or-later
"""V246. Check the second lock release in the original manager continuation."""
from test_startup_usb_gate_ready import (CLIENT, CURRENT, DONE, LOCK, MANAGER, RESULT, order,
                                         park, ready, resume, signal)
from test_startup_usb_gate_wait import BEFORE, open_post, segment, state
from test_startup_usb_tick_late import NOTE, NOTIFY, SAVED, STOP, timer
from test_services import REGS
from test_usb_replay import run, v

AFTER = 0xfe49d960


def publish(r):
    batch = open_post(r)
    segment(r, RESULT+1, BEFORE, [*batch[:4], batch[-1]])
    order(r, MANAGER, CLIENT)
    v.require(r.load(CURRENT) == MANAGER and state(r) == (0, 0, 0, 0)
              and r.load(LOCK+8) == 1 and not r.load(DONE+8), "before second release")
    r.cpu.ctl_remove_cache(AFTER, AFTER+8)
    segment(r, BEFORE+1, AFTER, [])
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(LOCK+8) == 1, "lock stays available")
    segment(r, AFTER+1, STOP, [NOTE, NOTIFY, timer(76)])
    v.require(r.load(CURRENT) == MANAGER and state(r) == (2, 2, 2, 0)
              and r.load(SAVED) == 76, "published")


def exercise(r):
    _, manager = ready(r)
    signal(r)
    park(r)
    resume(r, manager)
    publish(r)


if __name__ == "__main__":
    run("v246", exercise, [], "64 manager publications after the worker had already released the lock")
