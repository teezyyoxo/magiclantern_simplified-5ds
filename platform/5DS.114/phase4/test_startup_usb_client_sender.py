# SPDX-License-Identifier: GPL-2.0-or-later
"""V123. Use the new alternate open to install and invoke the message 11 sender."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import STACK, STOP
from test_startup_usb_access_budget import GIVE, LOG, TAKE
from test_startup_usb_client_reopen import (ALT, DECODE, LOOP, PACKET, RECORD, alternate,
                                             receive, segment, state)
from test_startup_usb_reschedule import message
from test_startup_usb_resume_sources import CALLBACKS
from test_startup_usb_selector_switch import FRESH, constructor
from test_usb_replay import run, v

ENTER, LEAVE = (0xfe3f4440, (), 7), (0xfe3f4448, (), 0)
EVENT = 0xfe3245ec


def opened(r):
    alternate(r)
    r.code.extend([(0xfe32417e, 0xfe3241ac), (0xfe4d315a, 0xfe4d3176),
                   (0xfe323f48, 0xfe323f4e), (0xfe324030, 0xfe3240ce), (EVENT, 0xfe324610)])
    r.store(ALT+8, 0)
    receive(r, 2)
    services = {0xfe49b862: 0xfe496f4e, 0xfe49b7f6: 0xfe496ee2}
    calls = [(services.get(pc, pc), args, result) for pc, args, result in constructor(r)]
    calls.extend([(TAKE, (102, 0), 0), (0xfe4dd2ca, (), 0), *([ENTER, LEAVE]*4),
                  (GIVE, (102,), 0), (LOG, (49, 1), 0), ENTER, (0xfe3f3daa, (7,), 0)])
    segment(r, DECODE+1, LOOP, calls)
    v.require(state(r) == (1, 1, 0, 2) and r.load(RECORD+32) == FRESH
              and r.load(RECORD+36) == r.load(ALT+8) == 1
              and tuple(r.load(p) for p in (ALT+32, ALT+36, 0xa858, 0xa85c)) == CALLBACKS,
              "alternate registration")


def emit(r, expected):
    # Execute through the callback return on a different stack.
    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    segment(r, EVENT+1, 0xfe324610, [(LOG, (49, 1), 0), (TAKE, (101, 0), 0),
                                    *message(r, expected)])
    r.cpu.context_restore(saved)
    v.require(r.load(PACKET) == expected, "alternate callback message")


def exercise(r):
    for count in (1, 2, 3):
        opened(r)
        v.require(r.load(RECORD+60) == 1, "retained USB count")
        if count != 1:
            r.store(RECORD+60, count)
        emit(r, 11 if count < 3 else 4)
        v.require(r.load(RECORD+60) == count, "count unchanged")


if __name__ == "__main__":
    run("v123", exercise, [], "192 alternate opens with 128 message 11 posts and 64 threshold controls")
