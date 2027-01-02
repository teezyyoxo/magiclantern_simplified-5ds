# SPDX-License-Identifier: GPL-2.0-or-later
"""V1101–1110. Follow the registered USB interrupt into the previously parked worker."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_PROT_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_SPSR)

import test_startup_usb_recovery_compare as prior
from test_services import REGS, STACK, STOP, Replay
from test_startup_peer_retry_irq import DISPATCH, LINE, MASK, VECTOR
from test_startup_usb_flag_timing import ALLOC, FIRST, ISR
from test_startup_usb_handoff_dispatch import SELECT, sample
from test_startup_usb_handoff_next import RECHECK
from test_startup_usb_handoff_post import ERROR, HANDLE, OWNER, PIN, REPLY
from test_startup_usb_manager_return import CLIENT_TOP, save
from test_startup_usb_recovery_compare import (ACCESS, CLIENT, COMPLETE, CURRENT, DONE, FREE, IDLE,
                                               INSTALL, LOG, LOOP, NEXT, POST, Q, QUEUE, SWITCH,
                                               WORKER, WRITE, recovery, until)
from test_startup_vectors import BOARD
from test_usb_replay import bundle, run, v, verify_v33

USB_IRQ = 170
ENTRY = VECTOR+8*USB_IRQ


def parked(r, point, profile, role, credit):
    frames = {}

    def trace(machine, pc, stop, *calls):
        if stop == COMPLETE:
            v.require(calls[-1][0] == INSTALL and not machine.load(ENTRY), "fresh USB vector")
            machine.code.extend(BOARD)
            # The service replay does not initialize the board's line limit.
            # Use the board initializer before the first USB registration.
            context = machine.cpu.context_save()
            until(machine, 0xfe0f77f5, 0xfe0f7806)
            machine.cpu.context_restore(context)
            v.require(machine.load(0x44d8) == 432, "board limit")
            until(machine, pc, stop, *calls[:-1])
            v.require(machine.load(ENTRY) == ISR+1 and not machine.load(ENTRY+4)
                      and machine.load(LINE+16) == USB_IRQ, "stock registration and enable")
            return
        until(machine, pc, stop, *calls)
        if stop == SWITCH and pc in (LOOP+1, NEXT+1):
            context = machine.cpu.context_save()
            if pc == LOOP+1:
                save(machine, CLIENT, CLIENT_TOP, frames)
            else:
                save(machine, WORKER, STACK-8192, frames)
            machine.cpu.context_restore(context)

    with patch.object(prior, "until", trace):
        prior.trial(r, point, profile, role, credit)
    v.require(set(frames) == {CLIENT, WORKER} and r.load(CURRENT) == IDLE, "parked pair")
    return frames


def interrupt(r, frames, credit):
    cpu = r.cpu
    sp, lr, frame = frames[WORKER]
    v.require(r.load(WORKER+80) == sp-64 and cpu.mem_read(sp-64, 64) == frame
              and r.load(QUEUE) == WORKER and r.load(ENTRY) == ISR+1, "original worker wait")
    visits = []

    def observe(cpu, pc, *_):
        visits.append((pc, cpu.reg_read(REGS[0]), r.load(CURRENT+4), r.load(0x44d0)))

    hooks = [cpu.hook_add(UC_HOOK_CODE, observe, begin=p, end=p)
             for p in (ISR, recovery.BUILDER, POST, recovery.RESUME)]
    r.code.extend([*DISPATCH, *MASK, (ISR, ISR+46), (0xfe3f3daa, 0xfe3f3db4)])
    r.code = [(a, b) for a, b in r.code if not a <= LOG < b]
    r.store(LINE, USB_IRQ)
    r.store(LINE+16, 0)
    cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
    cpu.reg_write(UC_ARM_REG_SPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_LR, STOP+4)
    perms = next(p for a, b, p in cpu.mem_regions() if a <= 0x80000000 <= b)
    kernel = bytes(cpu.mem_read(0x80000800, 2048))
    cpu.mem_protect(0x80000000, 4096, perms | UC_PROT_WRITE)
    try:
        until(r, 0x19, lr-1, (LOG, (49, 1), 0), (ALLOC, (12,), FIRST))
    finally:
        for hook in hooks:
            cpu.hook_del(hook)
        cpu.mem_protect(0x80000000, 4096, perms)
    v.require(visits == [(ISR, 0, 1, 1), (recovery.BUILDER, 21, 1, 1), (POST, 0x20002, 1, 1)]
              and [r.load(FIRST+i) for i in (0, 4, 8)] == [21, 0, 0], "IRQ posts command 21")
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == USB_IRQ
              and not r.load(0x44d0) and not r.load(CURRENT+4) and r.load(CURRENT) == WORKER
              and cpu.reg_read(UC_ARM_REG_SP) == sp and r.load(DONE+8) == credit, "IRQ return")
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (OWNER, ERROR))]
    until(r, lr, RECHECK, (FREE, (FIRST,), 0))


def reply(r, kind):
    r.code.append((HANDLE, 0xfe49d236))
    r.store(PIN, 1 << 16)
    until(r, RECHECK+1, HANDLE, sample(24, REPLY))
    until(r, HANDLE+1, SELECT, (LOG, (49, 1), 0), (OWNER, (), PIN),
          sample(24, 0), sample(24, REPLY), sample(25, kind),
          *(sample(i, 0) for i in (26, 27, 28)), (ACCESS, (WRITE, 24, REPLY), 0))


def trial(r, point, profile, credit, mode):
    frames = parked(r, point, profile, int(profile == "late"), credit)
    interrupt(r, frames, credit)
    if mode == "clear":
        until(r, RECHECK+1, NEXT, sample(24, 0), sample(29, 0))
    elif mode == "inactive":
        r.code.append((HANDLE, 0xfe49d236))
        r.store(PIN, 0)
        until(r, RECHECK+1, HANDLE, sample(24, REPLY))
        until(r, HANDLE+1, NEXT, (LOG, (49, 1), 0), (OWNER, (), PIN),
              (ERROR, (49, 3), 0), sample(29, 0))
    else:
        reply(r, 2)
        until(r, SELECT+1, NEXT, sample(29, 0))
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == IDLE and r.load(DONE+8) == credit and r.load(Q) == CLIENT
              and r.load(QUEUE) == WORKER and not r.load(DONE), "back to idle")


def exercise(r):
    r.code.extend(BOARD)
    for limit in (0, 170, 171, 432):
        r.store(0x44d8, limit)
        r.store(LINE+16, 0)
        r.store(ENTRY, 0)
        Replay.call(r, INSTALL, (0, USB_IRQ, ISR+1, 0), 0)
        v.require(r.load(ENTRY) == ISR+1 and not r.load(ENTRY+4)
                  and r.load(LINE+16) == (USB_IRQ if limit > USB_IRQ else 0), "enable limit")


if __name__ == "__main__":
    run("v1110", exercise, [], "64 USB registrations across four board limits")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for credit in (0, 1):
            for profile, mode in (("ack", "clear"), ("late", "inactive"), ("missing", "reply")):
                trial(Replay(rom), point, profile, credit, mode)
                print("PASS: registered", point, profile, credit, mode, "driver 21")
