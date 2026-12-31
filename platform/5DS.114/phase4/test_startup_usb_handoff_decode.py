# SPDX-License-Identifier: GPL-2.0-or-later
"""V251. Carry the resumed V250 client into the actual command 22 dispatch."""
from unicorn.arm_const import UC_ARM_REG_R7

from test_startup_usb_dispatch import DRIVER, FREE
from test_startup_usb_gate_review import (CLIENT, CURRENT, DONE, FRESH, HEAD, OUT, Q, QUEUE,
                                          RECORD, WORKER, compare, order, segment)
from test_usb_replay import run, v

DECODED, CASE22, START = 0xfe49d36a, 0xfe49d562, 0xfe49dd82


def until(r, entry, stop, *calls):
    r.cpu.ctl_remove_cache(stop, stop+8)
    segment(r, entry, stop, calls)


def dispatch(r):
    compare(r, 1)

    def release(ptr):
        r.cpu.mem_write(ptr, bytes([0xa5])*12)
        return 0

    until(r, DECODED+1, CASE22, (FREE, (OUT,), release))
    order(r, WORKER)
    v.require(r.cpu.reg_read(UC_ARM_REG_R7) == 22 and r.load(OUT) == 0xa5a5a5a5
              and r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and not r.load(QUEUE)
              and r.load(RECORD+36) == 1 and r.load(RECORD+32) == FRESH
              and not r.load(HEAD) and not r.load(DONE+8), "dispatch before new signal")


def exercise(r):
    dispatch(r)
    until(r, CASE22+1, START)
    v.require(r.load(DRIVER+8) == 1, "driver enable requested")


if __name__ == "__main__":
    run("v251", exercise, [], "64 command 22 dispatches with a released envelope and no available completion")
