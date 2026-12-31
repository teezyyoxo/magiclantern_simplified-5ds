# SPDX-License-Identifier: GPL-2.0-or-later
"""V209. Make the manager wait on a separate empty queue after selection."""
from test_startup_usb_priority_block import BLOCK, BUFFER, HANDLE, OUT, Q, SWITCH
from test_startup_usb_priority_post import (BEFORE, CLIENT, CURRENT, DEST, MANAGER, NOTE,
                                            NOTIFY, REGS, RELEASE, SAVED, STACK, STOP,
                                            UC_ARM_REG_LR, UC_ARM_REG_SP, order, segment,
                                            state, timer, waiting_open)
from test_usb_replay import run, v

OTHER, QUEUE = HANDLE-2, Q-44


def block(r, handle=OTHER):
    r.cpu.mem_write(QUEUE, bytes(44))
    r.store(QUEUE+16, 1200)
    r.store(QUEUE+20, 0x112000)
    r.store(QUEUE+36, 0x10000)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (handle, BUFFER+128, 0)):
        r.cpu.reg_write(reg, arg)
    segment(r, BLOCK, SWITCH, [])


def finish(r):
    segment(r, BEFORE+1, STOP, [RELEASE, NOTE, NOTIFY, timer(76)])


def resume(r, saved):
    r.cpu.context_restore(saved)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), STOP, [])
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(OUT) == DEST and r.load(DEST) == 2,
              "open received")


def exercise(r):
    saved = waiting_open(r)
    finish(r)
    block(r)
    v.require(r.load(CURRENT) == CLIENT and r.load(QUEUE) == MANAGER, "manager blocked")
    order(r, CLIENT)
    resume(r, saved)
    v.require(state(r) == (2, 2, 2, 0) and r.load(SAVED) == 76, "selector before receive")


if __name__ == "__main__":
    run("v209", exercise, [], "64 manager blocks and 64 returns to the client receive")
