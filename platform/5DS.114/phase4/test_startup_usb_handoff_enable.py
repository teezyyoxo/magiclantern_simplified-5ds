# SPDX-License-Identifier: GPL-2.0-or-later
"""V254. Check both registration results at the command 22 completion boundary."""
from test_startup_usb_flag_timing import ISR
from test_startup_usb_gate_wait import SIGNAL
from test_startup_usb_handoff_callback import DONE, QUEUE, REGISTER, REPLY, scan, until
from test_startup_usb_handoff_decode import DRIVER, RECORD
from test_usb_replay import run, v

INSTALL, COMPLETE = 0xfe3f4378, 0xfe49dde6


def install(r, reply=0, result=0):
    scan(r, 0, reply)
    before = r.load(QUEUE+16)
    until(r, REGISTER+1, COMPLETE, (INSTALL, (None, 170, ISR+1, 0), result))
    v.require(r.load(QUEUE+16) == before and r.load(DRIVER+20) == SIGNAL
              and not r.load(DONE+8) and r.load(RECORD+36) == 1, "before give")


def exercise(r):
    for reply in (0, REPLY):
        for result in (0, 5):
            install(r, reply, result)


if __name__ == "__main__":
    run("v254", exercise, [], "256 registrations with two service results and two queue states before completion")
