# SPDX-License-Identifier: GPL-2.0-or-later
"""V641–650. Return through the processor exception vector during USB startup."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP, UC_ARM_REG_SPSR)
from test_services import REGS, STACK, STOP, Replay
from test_startup_request import DRIVER, INFO
from test_startup_serial import DISPATCH, LINE, MASK, VECTOR
from test_startup_reboot_dialog import KEY, REBOOT, SET
from test_startup_usb_power_gui import PROP, page
from test_startup_usb_ipc_recovery import (ACK, AFTER, ASSERT, CURRENT, DECISION, DUE, FINISH,
                                           OWNER, POWER_TASK, STAGES, SWITCH, bulk,
                                           check_usb, expire, interrupt, overlap, release_usb,
                                           resume, semaphore, service, stalled, suspend_task,
                                           until)
from test_usb_replay import bundle, run, v, verify_v33

LINE_ID, HANDLER = 0x8a, 0x8000864c
SITES = (0xfe6a15ce, 0xfe72ef8a, 0xfe737ec0, 0xfe14143a, 0xfe3d86c0)
DIALOGS = (0xfe72efaa, 0xfe737ee0, 0xfe6a11e8, 0xfe72eef2, 0xfe737e3a, 0xfe6a0fa0)
PROFILES = ("released", "last", "selected", "suspended", "idle", "silent")


def monitor(r):
    seen = []

    def observe(cpu, pc, size, data):
        arg = cpu.reg_read(REGS[0])
        if pc == SET and arg != KEY:
            return
        if pc == 0xfe61b1a2:
            seen.append(("controller", arg))
        elif pc == HANDLER:
            v.require(cpu.reg_read(UC_ARM_REG_CPSR) & 0x80 and
                      r.load(0x44d0) == r.load(CURRENT+4) == 1, "processor interrupt context")
            seen.append(("completion", r.load(0x44d4)))
        else:
            seen.append(("request path", pc))

    for pc in (*SITES, *DIALOGS, SET, REBOOT, HANDLER, 0xfe61b1a2):
        r.cpu.hook_add(UC_HOOK_CODE, observe, begin=pc, end=pc)
    return seen


def save_waiter(r, power):
    # V600 keeps this frame as an emulator context. Run the actual switch
    # prologue to store it in the power task's stack slot before IRQ return.
    cpu = r.cpu
    saved = cpu.context_save()
    cpu.context_restore(power)
    sp = cpu.reg_read(UC_ARM_REG_SP)
    lr = cpu.reg_read(UC_ARM_REG_LR)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == SWITCH and cpu.reg_read(REGS[2]) == POWER_TASK+80,
              "power task switch")
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(POWER_TASK+80) == sp-64 and r.load(sp-12) == lr, "saved wait frame")
    cpu.context_restore(saved)
    return lr-1, sp


def vector(r, waiter=None):
    cpu = r.cpu
    page(r, LINE)
    for addr in (0x44b0, 0x44b4, 0x549c):
        r.store(addr, r.load(0xfeeaa720+addr-0x4000))
    previous = r.code[:]
    r.code.extend([*DISPATCH, *MASK])
    before = r.load(CURRENT)
    v.require(r.load(VECTOR+8*LINE_ID) == HANDLER+1 and not r.load(0x44d0)
              and not r.load(CURRENT+4), "installed vector with no active interrupt")
    # The interrupt ID and exception entry state are the only IRQ inputs.
    r.store(LINE, LINE_ID)
    r.store(LINE+16, 0)
    cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd2)
    cpu.reg_write(UC_ARM_REG_SPSR, 0x73)
    cpu.reg_write(UC_ARM_REG_LR, STOP+4)
    dest, sp = waiter or (STOP, STACK-12288)
    perms = next(p for a, b, p in cpu.mem_regions() if a <= 0x80000000 <= b)
    kernel = bytes(cpu.mem_read(0x80000800, 2048))
    cpu.mem_protect(0x80000000, 4096, perms | UC_PROT_WRITE)
    try:
        until(r, 0x19, dest, INFO, DRIVER)
    finally:
        r.code = previous
        cpu.mem_protect(0x80000000, 4096, perms)
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == LINE_ID
              and not r.load(0x44d0) and not r.load(CURRENT+4) and cpu.reg_read(UC_ARM_REG_SP) == sp
              and r.load(CURRENT) == (POWER_TASK if waiter else before), "vector return")
    if waiter:
        v.require(before == bulk.IDLE and r.load(bulk.IDLE+80) == STACK-12288-64,
                  "interrupted idle context saved")


def trial(r, stage, profile):
    seen = monitor(r)
    saved = []

    def deadline(replay, frames, due):
        previous = replay.code[:]
        overlap(replay, frames, due, saved)
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    v.require(outer == DUE, "pending processor deadline")
    release_usb(r, frames, now)
    entry, power, _, r.code, count = saved
    v.require(entry == VECTOR+8*LINE_ID and count == 8, "processor line")
    r.store(0x46bc, count)
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE, DUE)
    waiter = save_waiter(r, power)
    if profile != "released":
        service(r, DUE-1, bulk.IDLE, DUE)
    success = profile in ("released", "last")
    if success:
        vector(r, waiter)
        until(r, waiter[0]+1, AFTER, (bulk.REARM, bulk.stamp(0), 0))
        v.require(not r.cpu.reg_read(REGS[0]) and not r.load(bulk.HEAD), "wait completed")
        until(r, AFTER+1, STOP, *FINISH)
        v.require(r.load(semaphore(r, OWNER)+8) == 1 and not r.load(semaphore(r, ACK)+8),
                  "channel returned")
        check_usb(r)
        suspend_task(r, 0xfe0ef02f)
    else:
        service(r, DUE, POWER_TASK)
        if profile == "selected":
            vector(r)
        resume(r, power, False)
        expire(r)
        r.code.append((ASSERT, ASSERT+4))
        until(r, ASSERT, DECISION)
        suspend_task(r, DECISION+1)
        stalled(r, int(profile == "selected"))
        if profile == "suspended":
            vector(r)
    for ms in (120000, 180000, 300000):
        service(r, ms, bulk.IDLE)
        if profile == "idle" and ms == 180000:
            vector(r)
        check_usb(r)
        if not success:
            stalled(r, int(profile in ("selected", "suspended") or
                           (profile == "idle" and ms >= 180000)))
    expected = [("controller", PROP)]
    if profile != "silent":
        expected.append(("completion", LINE_ID))
    v.require(seen == expected, f"observed startup calls {seen}")


def exercise(r):
    trial(r, "header", "last")


def sweep(rom):
    for stage in STAGES:
        for profile in PROFILES:
            r = Replay(rom)
            trial(r, stage, profile)
            print("PASS: vector", stage, profile, "owner", r.load(semaphore(r, OWNER)+8),
                  "credit", r.load(semaphore(r, ACK)+8), "USB suspended")


if __name__ == "__main__":
    run("v650", exercise, [], "64 processor vector returns to the waiting task before timeout")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
