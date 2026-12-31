# SPDX-License-Identifier: GPL-2.0-or-later
"""V256. Check the next receive when the scan requested no reply work."""
from test_startup_usb_gate_release import IDLE, MANAGER, SWITCH
from test_startup_usb_handoff_release import (CLIENT, CURRENT, DONE, HEAD, NEXT, Q, QUEUE,
                                              WORKER, finish, order, until)
from test_usb_replay import run, v


def idle(r, start=NEXT+1):
    until(r, start, SWITCH)
    order(r, IDLE, priority=31)
    v.require(r.load(CURRENT) == IDLE and r.load(Q) == CLIENT and r.load(Q+44) == MANAGER
              and r.load(QUEUE) == WORKER and r.load(QUEUE+16) == 10 and not r.load(HEAD)
              and not r.load(DONE) and r.load(DONE+8) == 1, "three empty receives")
    return r.cpu.context_save()


def exercise(r):
    finish(r)
    idle(r)


if __name__ == "__main__":
    run("v256", exercise, [], "64 empty driver receives with one completion available and all three tasks blocked")
