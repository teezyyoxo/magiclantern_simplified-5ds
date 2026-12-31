# SPDX-License-Identifier: GPL-2.0-or-later
"""V240. Preserve the interrupted manager stack while the waiter blocks elsewhere."""
from test_startup_usb_priority_block import BLOCK, BUFFER, HANDLE, Q
from test_startup_usb_priority_post import (NOTE, NOTIFY, REGS, STACK, STOP, UC_ARM_REG_LR,
                                            UC_ARM_REG_SP, timer)
from test_startup_usb_tick_setup import (CLIENT, CURRENT, MANAGER, PEER, SAVED, SWITCH, order,
                                         preempt, segment, state)
from test_usb_replay import run, v


def exercise(r):
    _, manager = preempt(r)
    other = Q-44
    r.cpu.mem_write(other, bytes(44))
    r.store(other+16, 1200)
    r.store(other+20, 0x112000)
    r.store(other+36, 0x10000)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (HANDLE-2, BUFFER+128, 0)):
        r.cpu.reg_write(reg, arg)
    segment(r, BLOCK, SWITCH, [])
    order(r, MANAGER, CLIENT)
    v.require(r.load(CURRENT) == MANAGER and r.load(other) == PEER, "manager next")
    r.cpu.context_restore(manager)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), STOP, [NOTE, NOTIFY, timer(76)])
    v.require(state(r) == (2, 2, 2, 0) and r.load(SAVED) == 76, "manager completed")


if __name__ == "__main__":
    run("v240", exercise, [], "64 manager continuations after the higher priority waiter blocks")
