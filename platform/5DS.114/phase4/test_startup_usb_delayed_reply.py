# SPDX-License-Identifier: GPL-2.0-or-later
"""V95. Place the stock controller interrupt around a timed-out flag read."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_fpga import BASE, GIVE, IRQ, LOG, PORT, WAIT, Sequence
from test_startup_usb_bus_worker import Bus, segment
from test_startup_usb_flag_interleave import CAPTURE, EXTRACT
from test_startup_usb_flag_owners import READY, REPLY
from test_startup_usb_status import READ
from test_usb_replay import run, v

DIRECT = 0xfe3dd88e


def begin(r):
    cpu = r.cpu
    cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    for reg, value in zip(REGS, (READ, 0x99, 0)):
        cpu.reg_write(reg, value)
    segment(r, DIRECT+1, WAIT, [])
    v.require(r.load(PORT+32) == 0x99000001 and r.load(PORT+36) == 0x6380,
              "controller flag read")


def interrupt(r, value, status):
    saved = r.cpu.context_save()
    r.store(PORT+16, status)
    r.store(PORT+52, value << 8)
    messages = [] if status == 1 else [(LOG, (0, 22), 0)]
    Replay.call(r, IRQ, (), 0, *messages, (GIVE, (0x300,), 0))
    r.cpu.context_restore(saved)
    v.require(not r.load(PORT+16) and not r.load(PORT+20)
              and r.load(BASE+16) == int(status != 1), "interrupt state")


def timed(r, mask, point, status):
    bus = Bus(r)
    r.store(PORT+52, (mask ^ 0x6000) << 8)
    begin(r)
    calls = Sequence.response(bus, 0, timeout=True)
    before = point == WAIT+4
    segment(r, WAIT+1, point, calls[:1] if before else calls)
    interrupt(r, mask, status)
    rest = calls[1:] if before else []
    if before and status != 1:
        rest.insert(-1, (0xfe465410, (), 0))
    segment(r, point+1, STOP, rest)
    result = mask if point != EXTRACT else mask ^ 0x6000
    v.require(r.cpu.reg_read(REGS[0]) == result and r.cpu.reg_read(UC_ARM_REG_SP) == STACK-4096
              and r.load(BASE+16) == int(not before and status != 1), "read and error cleanup")


def exercise(r):
    for mask in (READY, REPLY):
        for point in (WAIT+4, CAPTURE, EXTRACT):
            for status in (1, 2):
                timed(r, mask, point, status)


if __name__ == "__main__":
    run("v95", exercise, [], "768 timed flag reads with late controller interrupts")
