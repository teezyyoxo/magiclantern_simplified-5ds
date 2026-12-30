# SPDX-License-Identifier: GPL-2.0-or-later
"""V195. Stop a complete manager decision at the command 24 diagnostic."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_usb_client_gate import segment
from test_startup_usb_client_start import REPORT
from test_startup_usb_source_action import DECIDE
from test_startup_usb_source_return import (CLAIM, DECISION, DEST, DRIVER, INFO, NOTE, NOTIFY, OUT,
                                            PREFIX, RELEASE, SAVED, WAIT, open_post, post,
                                            setup_call, state, timer)
from test_usb_replay import run, v

EXPIRED = (*WAIT[:2], 9)


def start(r, status):
    setup_call(r)
    r.store(DRIVER+28, status)
    r.store(DEST, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0)
    r.cpu.reg_write(REGS[1], 65)
    segment(r, DECIDE+1, REPORT, [DECISION, *PREFIX, INFO, CLAIM, *post(r, 24), EXPIRED])
    v.require(r.cpu.reg_read(REGS[2]) == 0x20c and r.load(OUT) == 24
              and not r.load(DRIVER) and state(r) == (0, 0, 0, 0)
              and not r.load(DEST) and not r.load(SAVED), "before diagnostic return")


def exercise(r):
    start(r, 2)
    segment(r, REPORT+1, STOP, [(REPORT, (None, None, 0x20c), 0), *open_post(r),
                                RELEASE, NOTE, NOTIFY, timer(76)])
    v.require(state(r) == (2, 2, 2, 0) and r.load(DEST) == 2 and r.load(SAVED) == 76,
              "timer after supplied return")


if __name__ == "__main__":
    run("v195", exercise, [], "64 command 24 expiry stops and 64 supplied diagnostic returns")
