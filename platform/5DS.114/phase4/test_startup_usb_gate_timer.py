# SPDX-License-Identifier: GPL-2.0-or-later
"""V242. Stop on the first selection when command 24 has no available signal."""
from test_startup_clocked import HEAD, TIMER
from test_startup_usb_gate_wait import (CLIENT, CURRENT, DONE, LOCK, MANAGER, WAIT24, order, posted,
                                         REGS, STACK, STOP, UC_ARM_REG_LR, UC_ARM_REG_SP,
                                         segment, start, state)
from test_startup_usb_priority_block import DRIVER as WORKER, Q, SWITCH
from test_startup_usb_priority_ties import READY
from test_startup_usb_tick_rotate import CLOCK, PROGRAM
from test_usb_replay import run, v


def origin(r):
    def zero(sec, ns):
        r.store(sec, 0)
        r.store(ns, 0)
        return 0
    return (CLOCK, (None, None), zero)


def separate(r, entry, args=(), calls=()):
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, args):
        r.cpu.reg_write(reg, arg)
    segment(r, entry, STOP, calls)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK-8192, "separate stack restored")
    return r.cpu.reg_read(REGS[0])


def schedule(r):
    r.code.extend([*TIMER, (0x2f64, 0x2f84)])
    r.store(HEAD, 0)
    r.store(HEAD+4, 0)
    r.cpu.mem_write(MANAGER+60, bytes([128, 1]))
    frame = r.cpu.context_save()
    r.store(WORKER+8, 25)
    r.store(WORKER+48, WORKER)
    separate(r, READY, (0, WORKER, 0, 0))
    r.cpu.context_restore(frame)


def wait(r):
    client = start(r)
    schedule(r)
    posted(r)
    segment(r, WAIT24+1, SWITCH, [origin(r), (PROGRAM, (15, 0), 0)])
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT
              and r.load(DONE) == MANAGER
              and r.load(DONE+8) == 0xffffffff and r.load(HEAD) == MANAGER+40
              and not r.load(LOCK+8) and state(r) == (0, 0, 0, 0), "setup waiting")
    return client, r.cpu.context_save()


def exercise(r):
    wait(r)


if __name__ == "__main__":
    run("v242", exercise, [], "64 command 24 waits arming a 15 second timer while the lock stays held")
