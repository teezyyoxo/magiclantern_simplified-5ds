# SPDX-License-Identifier: GPL-2.0-or-later
"""V234. Distinguish a zero delay from a real block with a queued peer."""
from test_services import REGS, STACK, STOP
from test_startup_usb_priority_return import UC_ARM_REG_LR, UC_ARM_REG_SP, segment
from test_startup_usb_priority_ties import SWITCH
from test_startup_usb_tick_slice import (CLIENT, CURRENT, HEAD, MANAGER, Replay, SLEEP, order,
                                         timing)
from test_usb_replay import run, v

CLOCK = 0x80006f84
PROGRAM = 0x80006e04


def sleep(r, delay=1, task=MANAGER, selected=CLIENT):
    def origin(sec, ns):
        r.store(sec, 0)
        r.store(ns, 0)
        return 0
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], delay)
    r.cpu.mem_write(task+60, bytes([128, 1]))
    segment(r, SLEEP, SWITCH, [(CLOCK, (None, None), origin),
                                (PROGRAM, divmod(delay*1000000, 1000000000), 0)])
    v.require(r.load(CURRENT) == selected and r.load(HEAD) == task+40, "sleep switched")
    return r.cpu.context_save()


def exercise(r):
    timing(r)
    Replay.call(r, SLEEP, (0,), 0)
    v.require(not r.load(HEAD) and r.load(CURRENT) == MANAGER, "zero delay")
    order(r, MANAGER, CLIENT)
    sleep(r)
    order(r, CLIENT)
    v.require(r.load(MANAGER+56) == 1000000, "one millisecond")


if __name__ == "__main__":
    run("v234", exercise, [], "64 zero delays and 64 one millisecond sleeps with equal priority peers")
