# SPDX-License-Identifier: GPL-2.0-or-later
"""V168. Load the cold six-row sequence and dispatch after both event orders."""
from unicorn.arm_const import UC_ARM_REG_R5

from test_services import REGS
from test_startup_usb_boot_delivery import LOCK, LOG, UNLOCK
from test_startup_usb_boot_late import FILE, POST_STAGE, SEQ, USB, notify, setup, signal, state
from test_startup_usb_client_switch import BOOT, segment
from test_usb_replay import run, v

ROWS, WORKER, HANDLER = 0x4594, 0xfe0fce88, 0xfe0f11dc
RECEIVE = 0xfe3f4498


def advance(r, first):
    setup(r)
    r.cpu.mem_write(ROWS, bytes(r.cpu.mem_read(BOOT+ROWS-0x4000, 72)))
    r.code.append((WORKER, 0xfe0fcf2c))
    for off, val in ((16, 1), (20, ROWS), (24, 6), (32, r.load(ROWS+48))):
        r.store(SEQ+off, val)
    v.require(r.load(SEQ+32) == USB|FILE and r.load(ROWS+52) == HANDLER+1, "cold stage")
    signal(r, first, 0, notify(USB|FILE))
    last = (USB|FILE) ^ first
    signal(r, last, 0, [*notify(last), POST_STAGE])

    def receive(queue, dest, timeout):
        r.store(dest, 4)
        return 0

    r.cpu.reg_write(REGS[0], SEQ)
    segment(r, WORKER+1, 0xfe0fceec, [(RECEIVE, (70, None, 0), receive),
                                  (LOG, (0, 5, None, 50, 4), 0), LOCK, UNLOCK])
    v.require(r.cpu.reg_read(UC_ARM_REG_R5) == HANDLER+1 and not r.cpu.reg_read(REGS[0]),
              "selected handler and argument")
    v.require(r.load(SEQ+28) == 5 and r.load(SEQ+32) == 0x209000
              and state(r) == (0, 0, 0, 0), "next stage before handler")


def exercise(r):
    for first in (USB, FILE):
        advance(r, first)


if __name__ == "__main__":
    run("v168", exercise, [], "128 stage four dispatches into the next cold mask")
