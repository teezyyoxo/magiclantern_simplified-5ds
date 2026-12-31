# SPDX-License-Identifier: GPL-2.0-or-later
"""V236. Return from delay after the running client blocks for more work."""
from test_startup_usb_priority_block import Q
from test_startup_usb_priority_return import (REGS, STOP, UC_ARM_REG_LR, block, segment)
from test_startup_usb_tick_dispatch import (CLIENT, CURRENT, HEAD, MANAGER, expired, irq_return, order)
from test_usb_replay import run, v


def exercise(r):
    saved = expired(r, 200)
    irq_return(r, CLIENT)
    r.store(0x46bc, 2)
    r.store(0x5d50, Q-44)
    block(r)
    order(r, MANAGER)
    v.require(r.load(CURRENT) == MANAGER and r.load(Q-44) == CLIENT, "selected on block")
    r.cpu.context_restore(saved)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), STOP, [])
    v.require(not r.load(HEAD) and not r.cpu.reg_read(REGS[0]), "successful delay return")


if __name__ == "__main__":
    run("v236", exercise, [], "64 returns to the delayed manager after client blocking")
