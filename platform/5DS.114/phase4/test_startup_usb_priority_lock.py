# SPDX-License-Identifier: GPL-2.0-or-later
"""V212. Supply a higher client priority on the same blocked client path."""
from test_startup_usb_client_start import REPORT
from test_startup_usb_priority_change import (CLIENT, CURRENT, DECODE, FRESH, MANAGER, REGS,
                                              SAVED, WAIT, constructor, decode, open_post,
                                              segment, setup, state)
from test_startup_usb_priority_block import SWITCH
from test_startup_usb_priority_ties import order
from test_usb_replay import run, v


def diagnostic(r, saved):
    decode(r, saved)
    segment(r, DECODE+1, REPORT, constructor(r)[:4])
    v.require(r.cpu.reg_read(REGS[2]) == 0x52c and not r.load(FRESH+64)
              and not r.load(SAVED) and state(r) == (0, 0, 0, 0), "client before publication")


def exercise(r):
    saved = setup(r)
    # Comparison only. The observed cold priority is 25.
    r.store(CLIENT+8, 24)
    segment(r, 0xfe49d913, SWITCH, [WAIT, *open_post(r)[:4]])
    order(r, CLIENT, priority=24)
    order(r, MANAGER)
    v.require(r.load(CURRENT) == CLIENT, "priority switch during post")
    diagnostic(r, saved)


if __name__ == "__main__":
    run("v212", exercise, [], "64 priority 24 comparison wakes before selector publication")
