# SPDX-License-Identifier: GPL-2.0-or-later
"""V213. Test an explicit equal-priority rotation before the manager returns."""
from test_services import REGS, STACK, STOP
from test_startup_usb_priority_change import deliver, setup
from test_startup_usb_priority_lock import CLIENT, CURRENT, MANAGER, SWITCH, diagnostic, order, segment
from test_startup_usb_priority_return import UC_ARM_REG_LR, UC_ARM_REG_SP
from test_usb_replay import run, v

ROTATE = 0x80000b11


def rotate(r, priority=0xffffffff):
    r.code.append((ROTATE-1, 0x80000b60))
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], priority)
    segment(r, ROTATE, SWITCH, [])
    order(r, CLIENT, MANAGER)
    v.require(r.load(CURRENT) == CLIENT, "row rotated")


def exercise(r):
    saved = setup(r)
    deliver(r)
    rotate(r)
    diagnostic(r, saved)


if __name__ == "__main__":
    run("v213", exercise, [], "64 equal priority rotations before driver release")
