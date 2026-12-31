# SPDX-License-Identifier: GPL-2.0-or-later
"""V231. Rotate at depth two and observe the final release."""
from test_services import REGS, STACK, STOP
from test_startup_usb_priority_return import UC_ARM_REG_LR, UC_ARM_REG_SP, segment
from test_startup_usb_priority_ties import SWITCH
from test_startup_usb_tick_switch import (CLIENT, CURRENT, HOLD, MANAGER, REQUEST, RESUME, SELF,
                                           Replay, depth, order, pair)
from test_usb_replay import run, v


def switch(r, entry, *args):
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    for reg, arg in zip(REGS, args):
        r.cpu.reg_write(reg, arg)
    segment(r, entry, SWITCH, [])


def exercise(r):
    pair(r)
    Replay.call(r, HOLD, (), 0)
    Replay.call(r, HOLD, (), 0)
    Replay.call(r, REQUEST, (SELF,), 0)
    order(r, CLIENT, MANAGER)
    Replay.call(r, RESUME, (), 0)
    v.require(depth(r, MANAGER) == 1 and r.load(CURRENT) == MANAGER, "inner return")
    switch(r, RESUME)
    v.require(not depth(r, MANAGER) and r.load(CURRENT) == CLIENT, "outer switch")


if __name__ == "__main__":
    run("v231", exercise, [], "128 nested dispatch holds with a switch only at the outer release")
