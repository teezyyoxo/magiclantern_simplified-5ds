# SPDX-License-Identifier: GPL-2.0-or-later
"""V1200 companion. Put a second USB notice ahead of a ready client."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_SPSR

import test_startup_usb_retained_credit as flow
from test_services import Replay, STOP
from test_startup_usb_callback_recovery import (CLIENT_TOP, INSTALLED, RECORD, ROUTE, TRACE,
                                                asleep, client, irq, watch)
from test_startup_usb_flag_timing import SECOND
from test_usb_replay import bundle, v, verify_v33


def busy(r, credit):
    cpu = r.cpu
    sp = cpu.reg_read(UC_ARM_REG_SP)
    v.require(r.load(irq.CURRENT) == irq.WORKER and r.load(irq.ENTRY) == irq.ISR+1
              and r.load(irq.QUEUE+16) == 10 and not r.load(irq.QUEUE), "active worker")
    # Supply a bounded IRQ return address. Check the resumed task and
    # stack, then continue at the worker's original receive instruction.
    saved = cpu.context_save()
    r.store(irq.LINE, irq.USB_IRQ)
    r.store(irq.LINE+16, 0)
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
    cpu.reg_write(UC_ARM_REG_SPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_LR, STOP+4)
    perms = next(p for a, b, p in cpu.mem_regions() if a <= 0x80000000 <= b)
    kernel = bytes(cpu.mem_read(0x80000800, 2048))
    cpu.mem_protect(0x80000000, 4096, perms | UC_PROT_WRITE)
    try:
        irq.until(r, 0x19, STOP, (irq.LOG, (49, 1), 0), (irq.ALLOC, (12,), SECOND))
    finally:
        cpu.mem_protect(0x80000000, 4096, perms)
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(irq.LINE+16) == irq.USB_IRQ
              and not r.load(0x44d0) and not r.load(irq.CURRENT+4)
              and r.load(irq.CURRENT) == irq.WORKER and cpu.reg_read(UC_ARM_REG_SP) == sp
              and r.load(irq.DONE+8) == credit and r.load(irq.QUEUE+16) == 0x1000a
              and [r.load(SECOND+i) for i in (0, 4, 8)] == [21, 0, 0], "second notice buffered")
    cpu.context_restore(saved)


def trial(r, point, profile, cut, credit):
    with patch.object(client, "asleep", lambda m: asleep(m, cut, CLIENT_TOP)):
        frames = irq.parked(r, point, profile, int(profile == "late"), credit)
    events = []

    def inject(machine, pc, end, *calls):
        if pc != irq.NEXT+1:
            return irq.until(machine, pc, end, *calls)
        v.require(end == irq.SWITCH and machine.load(flow.MESSAGE) == 10
                  and machine.load(RECORD+60) == 1, "first reply delivered")
        flow.order(machine, irq.WORKER, irq.CLIENT)
        watch(machine, events)
        busy(machine, credit)
        irq.until(machine, irq.NEXT+1, irq.RECHECK, (irq.FREE, (SECOND,), 0))
        irq.reply(machine, 13)
        machine.code.extend([(ROUTE, ROUTE+36), (INSTALLED, INSTALLED+18)])
        irq.until(machine, irq.SELECT+1, irq.NEXT, TRACE, (0xfe3f3e0c, (50, 3), 0), irq.sample(29, 0))
        flow.order(machine, irq.WORKER, irq.CLIENT)
        v.require(events == [INSTALLED, (RECORD+60, 4, 0), (RECORD+44, 4, 0)]
                  and machine.load(flow.MESSAGE) == 10 and not machine.load(RECORD+60)
                  and machine.load(irq.DONE+8) == credit, "message survives both clears")
        irq.until(machine, pc, end, *calls)

    with patch.object(flow, "until", inject):
        flow.deliver(r, frames, credit)
    v.require(events and not r.load(RECORD+60), "client decodes after kind 13")
    flow.close(r, frames, credit)
    flow.stop(r, frames, credit)
    v.require(irq.recovery.RESUME not in events, "no extra manager resume")


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for i, point in enumerate(irq.recovery.STAGES):
        for j, profile in enumerate(("ack", "late", "missing")):
            for credit in (0, 1):
                cut = (i+j+credit) % 4
                trial(Replay(rom), point, profile, cut, credit)
                print("PASS: paired", point, profile, cut, credit, "message 10 stop wake",
                      27 if credit else 23, "remaining", credit)
