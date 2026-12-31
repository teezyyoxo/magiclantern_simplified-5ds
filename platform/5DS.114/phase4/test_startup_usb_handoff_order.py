# SPDX-License-Identifier: GPL-2.0-or-later
"""V270. Enter the stop deadline and inspect the worker's earlier command."""
from unicorn.arm_const import UC_ARM_REG_R7

from test_startup_usb_gate_review import CLOCK, HEAD, PROGRAM, SWITCH, UC_ARM_REG_LR
from test_startup_usb_handoff_close import (DONE, OUT, QUEUE, REGS, STOP_PACKET, WAIT23,
                                           stopping, until)
from test_startup_usb_handoff_decode import DECODED
from test_startup_usb_handoff_return import CLIENT, CURRENT, WORKER, order
from test_usb_replay import run, v


def blocked(r):
    worker = stopping(r)

    def clock(sec, ns):
        r.store(sec, 180)
        r.store(ns, 0)
        return 0

    until(r, WAIT23+1, SWITCH, (CLOCK, (None, None), clock), (PROGRAM, (190, 0), 0))
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(DONE) == CLIENT
              and r.load(DONE+8) == 0xffffffff and r.load(HEAD) == CLIENT+40,
              "stop blocked")
    client = r.cpu.context_save()
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODED)
    v.require(r.cpu.reg_read(UC_ARM_REG_R7) == 27 and r.cpu.reg_read(REGS[0]) == OUT
              and r.load(QUEUE+16) == 0x1000a and r.load(STOP_PACKET) == 23, "27 before 23")
    return client


def exercise(r):
    blocked(r)


if __name__ == "__main__":
    run("v270", exercise, [], "64 blocked stop requests selecting the worker that still owns command 27")
