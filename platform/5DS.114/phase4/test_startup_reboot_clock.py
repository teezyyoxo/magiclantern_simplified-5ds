# SPDX-License-Identifier: GPL-2.0-or-later
"""V650. Compare completion and timeout using the stock 10 ms clock handler."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_WRITE
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_SPSR)
from test_startup_reboot_timing import (ACK, AFTER, ASSERT, CURRENT, DECISION, DISPATCH, DUE,
                                        FINISH, LINE, LINE_ID, MASK, OWNER, POWER_TASK, PROP,
                                        REGS, STACK, STAGES, STOP, VECTOR, Replay, bulk, bundle,
                                        check_usb, expire, interrupt, monitor, overlap, page,
                                        release_usb, save_waiter, semaphore, service, stalled,
                                        suspend_task, until, v, vector, verify_v33)
from test_startup_usb_tick_slice import TICK

TIMER = 0x1b
CLOCK, ALARM = 0x44a0, 0x44a8


def timestamp(r, ptr):
    return r.load(ptr), r.load(ptr+4)


def clock_setup(r):
    page(r, LINE)
    for addr in (0x44b0, 0x44b4, 0x549c):
        r.store(addr, r.load(0xfeeaa720+addr-0x4000))
    r.code.extend([(0xfe0f786e, 0xfe0f78e4), (0xfe0f7954, 0xfe0f795c)])
    # Install the timer handler up to the counter configuration boundary.
    # The unrelated periodic callback is disabled for the final two ticks.
    r.store(0x449c, 0)
    r.store(VECTOR+8*TIMER, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(REGS[0], TICK)
    until(r, 0xfe0f78cb, 0xfe0f78e4)
    v.require(r.load(VECTOR+8*TIMER) == 0xfe0f786f and r.load(0x4498) == TICK,
              "timer handler installed")
    Replay.call(r, 0xfe0f7955, bulk.stamp(DUE), None)
    v.require(timestamp(r, ALARM) == timestamp(r, POWER_TASK+52) == bulk.stamp(DUE),
              "armed at the original processor deadline")
    r.store(CLOCK, 44)
    r.store(CLOCK+4, 990000000)


def pulse(r, ms, waiter=None):
    cpu = r.cpu
    before = r.code[:]
    r.code.extend([*DISPATCH, *MASK])
    v.require(timestamp(r, CLOCK) == bulk.stamp(ms-10) and r.load(CURRENT) == bulk.IDLE,
              "before timer interrupt")
    r.store(LINE, TIMER)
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
        until(r, 0x19, dest)
    finally:
        r.code = before
        cpu.mem_protect(0x80000000, 4096, perms)
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == TIMER
              and timestamp(r, CLOCK) == bulk.stamp(ms) and not r.load(0x44d0)
              and not r.load(CURRENT+4) and cpu.reg_read(UC_ARM_REG_SP) == sp
              and r.load(CURRENT) == (POWER_TASK if waiter else bulk.IDLE), "timer return")


def compare(r, stage, timer_first):
    saved = []
    seen = monitor(r)

    def deadline(replay, frames, due):
        previous = replay.code[:]
        overlap(replay, frames, due, saved)
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    release_usb(r, frames, now)
    entry, power, _, r.code, count = saved
    v.require(outer == DUE and entry == VECTOR+8*LINE_ID and count == 8, "integrated wait")
    r.store(0x46bc, count)
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE, DUE)
    waiter = save_waiter(r, power)
    clock_setup(r)
    ticks = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: ticks.append(timestamp(r, CLOCK)),
                   begin=TICK-1, end=TICK-1)
    pulse(r, 45000)
    v.require(not ticks and timestamp(r, ALARM) == bulk.stamp(DUE)
              and r.load(semaphore(r, ACK)) == POWER_TASK, "first tick too early")
    if timer_first:
        pulse(r, 45010, waiter)
        v.require(ticks == [bulk.stamp(45010)] and timestamp(r, ALARM) == (0, 0),
                  "one timeout at the next tick")
        until(r, waiter[0]+1, AFTER)
        v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(bulk.HEAD), "timer selected timeout")
        expire(r)
        r.code.append((ASSERT, ASSERT+4))
        until(r, ASSERT, DECISION)
        suspend_task(r, DECISION+1)
        stalled(r, 0)
        vector(r)
        stalled(r)
    else:
        vector(r, waiter)
        until(r, waiter[0]+1, bulk.REARM)
        v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:2]) == (0, 0), "cancel alarm")
        # Forward the two checked service arguments to the clock setter.
        until(r, 0xfe0f7955, AFTER)
        v.require(timestamp(r, ALARM) == (0, 0), "alarm cleared")
        v.require(not r.cpu.reg_read(REGS[0]) and not r.load(bulk.HEAD), "processor won")
        until(r, AFTER+1, STOP, *FINISH)
        suspend_task(r, 0xfe0ef02f)
        pulse(r, 45010)
        v.require(not ticks and r.load(semaphore(r, OWNER)+8) == 1, "no timeout after cancellation")
    service(r, 300000, bulk.IDLE)
    check_usb(r)
    if timer_first:
        stalled(r)
    v.require(seen == [("controller", PROP), ("completion", LINE_ID)], "startup calls")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected V33 directory and ROM1 path")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for stage in STAGES:
        for first in (False, True):
            compare(Replay(rom), stage, first)
            print("PASS: clock", stage, "timer first", first, "wait", 9 if first else 0)
