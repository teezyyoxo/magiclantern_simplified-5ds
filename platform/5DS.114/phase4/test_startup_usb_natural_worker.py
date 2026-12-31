# SPDX-License-Identifier: GPL-2.0-or-later
"""V294. Service only the earlier of two pending USB timers."""
from test_startup_usb_gate_timer import REGS, STOP, UC_ARM_REG_LR
from test_startup_usb_natural_release import (CURRENT, DONE, HEAD, IDLE, MANAGER, STACK,
                                             UC_ARM_REG_SP, WORKER, order, sleeping, stamp, until)
from test_startup_usb_tick_dispatch import REARM
from test_startup_usb_tick_return import EXIT, NEXT, OLD
from test_startup_usb_tick_slice import TICK
from test_usb_replay import run, v


def service(r, ms, target, due=None):
    r.code.extend([(0x80001976, 0x8000197a), (EXIT-1, 0x80000b10), (0x800008ee, 0x800008f2)])
    before = r.load(CURRENT)
    r.store(CURRENT+4, 1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, value in zip(REGS, stamp(ms)):
        r.cpu.reg_write(reg, value)
    calls = [] if due is None else [(REARM, stamp(due), 0)]
    until(r, TICK, STOP, *calls)
    r.store(CURRENT+4, 0)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, ptr in zip(REGS, (NEXT, OLD)):
        r.store(ptr, 0)
        r.cpu.reg_write(reg, ptr)
    until(r, EXIT, STOP)
    expected = (0, 0) if before == target else (target+80, before+80)
    v.require(r.load(CURRENT) == target and (r.load(NEXT), r.load(OLD)) == expected,
              "interrupt returned to selected task")


def wake(r, ms=20):
    frames = sleeping(r)
    service(r, 19, IDLE, 20)
    v.require(r.load(HEAD) == WORKER+40, "still asleep")
    service(r, ms, WORKER, 15000)
    order(r, WORKER)
    v.require(r.load(HEAD) == MANAGER+40 and r.load(DONE) == MANAGER, "only worker woke")
    return frames


def exercise(r):
    wake(r)


if __name__ == "__main__":
    run("v294", exercise, [], "64 paired deadlines checked at 19 and 20 milliseconds with interrupt return")
