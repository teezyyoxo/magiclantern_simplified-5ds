# SPDX-License-Identifier: GPL-2.0-or-later
"""V245. Locate timer removal between the worker wake and the manager return."""
from test_startup_usb_gate_queue import SWITCH
from test_startup_usb_gate_timer import REGS, UC_ARM_REG_LR
from test_startup_usb_gate_wake import (CLIENT, CURRENT, DONE, HEAD, LOCK, MANAGER, Q, QUEUE,
                                        RELEASE, WORKER, order, ready, segment, signal)
from test_startup_usb_tick_dispatch import REARM
from test_usb_replay import run, v

RESULT = 0xfe49d91e


def park(r):
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    segment(r, RELEASE+1, SWITCH, [])
    order(r, MANAGER)
    v.require(r.load(CURRENT) == MANAGER and r.load(QUEUE) == WORKER and r.load(Q) == CLIENT
              and r.load(LOCK+8) == 1, "worker blocked after releasing lock")
    return r.cpu.context_save()


def resume(r, frame, result=0):
    r.cpu.context_restore(frame)
    r.cpu.ctl_remove_cache(RESULT, RESULT+8)
    calls = [(REARM, (0, 0), 0)] if r.load(HEAD) else []
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT, calls)
    v.require(r.cpu.reg_read(REGS[0]) == result and not r.load(HEAD) and not r.load(HEAD+4),
              "wait return and timer cleanup")


def exercise(r):
    _, manager = ready(r)
    signal(r)
    park(r)
    v.require(r.load(HEAD) == MANAGER+40, "still linked before return")
    resume(r, manager)
    v.require(not r.load(DONE+8), "no credit")


if __name__ == "__main__":
    run("v245", exercise, [], "64 worker returns to receive followed by manager wait cleanup")
