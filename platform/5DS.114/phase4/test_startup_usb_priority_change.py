# SPDX-License-Identifier: GPL-2.0-or-later
"""V211. Continue both equal priority stacks from actual receive boundaries."""
from test_startup_usb_priority_close import (CLIENT, CURRENT, DECODE, ENTRY, LOOP, MANAGER,
                                             POST, Q, RECORD, asleep, order, release)
from test_startup_usb_priority_post import (BEFORE, CLAIM, DECIDE, DECISION, DEST, INFO, PREFIX,
                                            REGS, SAVED, STACK, STOP, UC_ARM_REG_LR, UC_ARM_REG_SP,
                                            WAIT, open_post, post, segment, state)
from test_startup_usb_priority_return import block, finish
from test_startup_usb_source_notify import ENABLE, FRESH, LOG, WAIT as ENABLE_WAIT, constructor
from test_startup_usb_client_open import OPEN
from test_usb_replay import run, v


def setup(r):
    saved = asleep(r)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0)
    r.cpu.reg_write(REGS[1], 65)
    r.cpu.ctl_remove_cache(0xfe49d912, 0xfe49d91a)
    r.cpu.ctl_remove_cache(BEFORE, BEFORE+8)
    r.code.remove((POST, POST+4))
    segment(r, DECIDE+1, 0xfe49d912, [DECISION, *PREFIX, INFO, CLAIM, *post(r, 24)])
    r.code.append((POST, POST+4))
    return saved


def deliver(r):
    start = open_post(r)
    segment(r, 0xfe49d913, BEFORE, [WAIT, *start[:4], start[-1]])
    order(r, MANAGER, CLIENT)
    v.require(r.load(CURRENT) == MANAGER and not r.load(Q) and state(r) == (0, 0, 0, 0),
              "manager retained before release")


def decode(r, saved):
    v.require(r.load(CURRENT) == CLIENT, "selected by scheduler")
    r.cpu.context_restore(saved)
    segment(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODE, release(r, DEST))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 2 and not r.load(RECORD+32),
              "open at client")
    r.code.remove((POST, POST+4))
    r.code.extend([(OPEN, ENTRY), (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                   (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                   (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680),
                   (0xfe31117e, 0xfe3111ee), (ENABLE, 0xfe310d4e), (0xfe49d738, 0xfe49d782)])


def enable(r):
    segment(r, DECODE+1, LOOP, [*constructor(r), (LOG, (49, 1), 0), *post(r, 22), ENABLE_WAIT])
    v.require(r.load(RECORD+32) == FRESH and r.load(FRESH+64) == 42
              and r.load(RECORD+36) == 1, "enabled")


def exercise(r):
    saved = setup(r)
    deliver(r)
    finish(r)
    block(r)
    decode(r, saved)
    enable(r)
    v.require(r.load(SAVED) == 76 and state(r) == (2, 2, 2, 0), "timer before enable")


if __name__ == "__main__":
    run("v211", exercise, [], "64 cold queue sequences reaching command 22 on the selected client")
