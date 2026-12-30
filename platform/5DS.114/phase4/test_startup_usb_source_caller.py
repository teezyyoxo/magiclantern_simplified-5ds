# SPDX-License-Identifier: GPL-2.0-or-later
"""V183. Deliver the posted open on a separate client stack before publication."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_usb_client_gate import CLIENT, DECODE, LOOP, RECORD, receive, segment
from test_startup_usb_client_open import OPEN
from test_startup_usb_client_start import REPORT
from test_startup_usb_selector_switch import FRESH, constructor
from test_startup_usb_source_action import DECIDE
from test_startup_usb_source_return import (CLAIM, DECISION, DEST, INFO, NOTE, NOTIFY, PACKET,
                                            PREFIX, RELEASE, SAVED, WAIT, open_post, post,
                                            setup_call, state, timer)
from test_usb_replay import run, v

BEFORE = 0xfe49d95a
PUBLISHED = 0xfe310f24


def pending(r):
    setup_call(r)
    r.code.extend([(OPEN, CLIENT), (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                   (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                   (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0)
    r.cpu.reg_write(REGS[1], 65)
    segment(r, DECIDE+1, BEFORE, [DECISION, *PREFIX, INFO, CLAIM, *post(r, 24), WAIT, *open_post(r)])
    v.require(state(r) == (0, 0, 0, 0) and not r.load(SAVED), "before release")


def packets(r):
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    segment(r, CLIENT+1, LOOP, [])
    for address in (PACKET, PACKET+64):
        receive(r, 3, address)
        segment(r, DECODE+1, LOOP, [])
    receive(r, 2, DEST)


def exercise(r):
    pending(r)
    manager = r.cpu.context_save()
    packets(r)
    segment(r, DECODE+1, REPORT, constructor(r)[:4])
    v.require(r.cpu.reg_read(REGS[2]) == 0x52c and not r.load(FRESH+64)
              and not r.load(RECORD+32) and not r.load(SAVED), "before handle")
    r.cpu.context_restore(manager)
    segment(r, BEFORE+1, STOP, [RELEASE, NOTE, NOTIFY, timer(76)])
    v.require(state(r) == (2, 2, 2, 0) and r.load(SAVED) == 76, "manager continued")


if __name__ == "__main__":
    run("v183", exercise, [], "64 actual client opens at selector zero before the manager continues")
