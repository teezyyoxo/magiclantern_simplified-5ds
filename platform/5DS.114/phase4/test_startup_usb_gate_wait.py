# SPDX-License-Identifier: GPL-2.0-or-later
"""V241. Use the manager's own lock and setup waits in the cold open path."""
from test_startup_usb_priority_change import (BEFORE, CLIENT, CURRENT, DECIDE, DECISION, INFO,
                                               MANAGER, POST, PREFIX, REGS, STACK, STOP,
                                               UC_ARM_REG_LR, UC_ARM_REG_SP, asleep, open_post,
                                               order, post, segment, state)
from test_startup_usb_source_driver import DRIVER
from test_startup_usb_tick_late import LOCK, finish, semaphore
from test_usb_replay import run, v

DONE, SIGNAL = LOCK+24, 72
WAIT24 = 0xfe49d912


def start(r, credit=0, available=1):
    client = asleep(r)
    semaphore(r, available)
    r.store(0x46b4, 36)
    r.cpu.mem_write(DONE, bytes(24))
    r.store(DONE+8, credit)
    r.store(DONE+12, 1)
    r.store(DRIVER+20, SIGNAL)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0)
    r.cpu.reg_write(REGS[1], 65)
    r.cpu.ctl_remove_cache(WAIT24, WAIT24+8)
    r.cpu.ctl_remove_cache(BEFORE, BEFORE+8)
    r.code.remove((POST, POST+4))
    return client


def posted(r):
    segment(r, DECIDE+1, WAIT24, [DECISION, *PREFIX, INFO, *post(r, 24)])
    v.require(not r.load(LOCK+8), "manager holds lock")
    r.code.append((POST, POST+4))


def publish(r, pc):
    batch = open_post(r)
    segment(r, pc, BEFORE, [*batch[:4], batch[-1]])
    order(r, MANAGER, CLIENT)
    v.require(r.load(CURRENT) == MANAGER and state(r) == (0, 0, 0, 0)
              and not r.load(DONE+8) and not r.load(LOCK+8), "setup credit consumed")
    finish(r)
    v.require(r.load(LOCK+8) == 1, "driver lock available")


def exercise(r):
    start(r, 1)
    posted(r)
    publish(r, WAIT24+1)


if __name__ == "__main__":
    run("v241", exercise, [], "64 manager opens using two native semaphore takes and a lock release")
