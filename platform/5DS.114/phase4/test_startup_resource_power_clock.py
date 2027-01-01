# SPDX-License-Identifier: GPL-2.0-or-later
"""V731–740. Restore the blocked resource worker directly from a timer IRQ."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_SPSR

from test_services import REGS, STACK, STOP, Replay
from test_startup_reboot_clock import (CLOCK, DISPATCH, LINE, MASK, TIMER, VECTOR, bulk, page,
                                       timestamp, until)
from test_startup_resource import GATE as CHECKS, TRACE
from test_startup_resource_handoff import (CURRENT, DATA, EVENT, LIMIT, MSG, OBJECT, PRIORITY,
                                           STAGE, SWITCH, TASK, append, inbox, init, mask, queue)
from test_startup_resource_interval import (ACTION, ACTIVE, COUNT, DEFER, GATE, prepare)
from test_startup_usb_priority_ties import PICK
from test_startup_worker import MACHINE, SLOT, WORKER, WORK_TOP, words
from test_usb_replay import bundle, run, v, verify_v33

RESOURCE = 0x325000
CHANNEL = 0x20012
START = 0x24db
SIDE = (CHANNEL+2, CHANNEL+4)


def configure(r):
    prepare(r, False)
    for addr in (RESOURCE, WORK_TOP-4, VECTOR, LINE):
        page(r, addr)
    for addr in (0x44b0, 0x44b4, 0x549c):
        r.store(addr, r.load(0xfeeaa720+addr-0x4000))
    inbox(r, CHANNEL)
    r.code.extend([*WORKER, *CHECKS, (0xfe3f4420, 0xfe3f4424), (0x2338, 0x23c2),
                   (0xfe1419ae, 0xfe1419e6), (0xfe3f44b8, 0xfe3f44bc), (0x23c2, 0x23f8),
                   (0xfe146130, 0xfe146136), (0xfe444cbe, 0xfe444cf2),
                   (ACTION, ACTION+8), (0xfe1428d2, 0xfe1428d8),
                   (SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)])
    r.store(SLOT, OBJECT)
    r.store(0x46bc, 11)
    q = r.load(0x5d50)+8*44
    queue(r, q, LIMIT, DATA)
    queue(r, q+44, 6, DATA+800)
    queue(r, q+88, 3, DATA+824)
    r.cpu.mem_write(OBJECT+0xac, words(*SIDE))
    Replay.call(r, 0xfe1419af, (), MACHINE, (0x10ea, (32,), MACHINE))
    r.store(OBJECT+8, MACHINE)
    v.require(r.load(MACHINE+16) == 0xfe9f0518 and r.load(MACHINE+24) == 2
              and r.load(0x7654) == MACHINE, "worker state table")
    return q


def park_worker(r, q):
    cpu = r.cpu
    lr = cpu.reg_read(UC_ARM_REG_LR)
    sp = cpu.reg_read(UC_ARM_REG_SP)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(q) == RESOURCE
              and r.load(q+12) == 1 and r.load(q+16) == LIMIT, "empty blocking receive")
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(RESOURCE+80) == sp-64 and r.load(sp-12) == lr, "saved resource frame")
    return lr-1, sp


def consume(msg):
    return [(0x1284, (msg,), 0), TRACE, TRACE]


def start(r, repeats, gated=False):
    q = configure(r)
    if gated:
        r.store(OBJECT+0xb4, 1)
        r.store(OBJECT+0x170, 1)
    visits = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: visits.append(r.load(CURRENT)),
                   begin=ACTION, end=ACTION)
    calls = []
    for i in range(1+repeats):
        msg = MSG+16*i
        Replay.call(r, STAGE, (TASK, OBJECT, EVENT, 0, 0), 0, (0x10ea, (16,), msg))
        calls.extend(consume(msg))
    append(r, RESOURCE, PRIORITY)
    Replay.call(r, PICK, (), RESOURCE)
    r.store(CURRENT, RESOURCE)
    r.cpu.reg_write(UC_ARM_REG_SP, WORK_TOP)
    r.cpu.reg_write(REGS[0], TASK)
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    until(r, START, SWITCH, *calls)
    worker = park_worker(r, q)
    v.require(visits == [RESOURCE] and r.load(COUNT) == 1 and not r.load(GATE)
              and r.load(DEFER) == int(bool(repeats)), "original resource visits")
    return q, worker, visits


def pulse(r, ms, waiter=None, task=RESOURCE, post=False):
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
        calls = [(0x10ea, (16,), MSG)] if post else []
        until(r, 0x19, dest, *calls)
    finally:
        r.code = before
        cpu.mem_protect(0x80000000, 4096, perms)
    v.require(cpu.mem_read(0x80000800, 2048) == kernel and r.load(LINE+16) == TIMER
              and timestamp(r, CLOCK) == bulk.stamp(ms) and not r.load(0x44d0)
              and not r.load(CURRENT+4) and cpu.reg_read(UC_ARM_REG_SP) == sp
              and r.load(CURRENT) == (task if waiter else bulk.IDLE), "timer return")


def dispatch(r, q, worker, visits, *calls):
    v.require(not r.load(q) and not r.load(q+12) and r.load(q+16) == LIMIT
              and r.load(CURRENT) == RESOURCE, "direct wake")
    steps = consume(MSG)
    steps[2:2] = calls
    until(r, worker[0]+1, SWITCH, *steps)
    parked = park_worker(r, q)
    v.require(visits == [RESOURCE, RESOURCE] and not r.load(DEFER)
              and r.load(COUNT) == 1 and not r.load(GATE), "worker rearmed")
    return parked


def trial(r, repeats, gated, base):
    init(r, bulk.IDLE)
    mask(r, False)
    append(r, bulk.IDLE, 31)
    r.store(0x5d50, 0x101000)
    q, worker, visits = start(r, repeats, gated)
    r.store(VECTOR+8*TIMER, 0xfe0f786f)
    r.store(CLOCK, bulk.stamp(base)[0])
    r.store(CLOCK+4, bulk.stamp(base)[1])
    for t in range(10, 221, 10):
        wake = t == 110 and bool(repeats)
        pulse(r, base+t, worker if wake else None, post=wake)
        if wake:
            dispatch(r, q, worker, visits)
        v.require(r.load(q) == RESOURCE and r.load(CURRENT) == bulk.IDLE,
                  "worker sleeping between ticks")
    v.require(len(visits) == 1+int(bool(repeats)) and not r.load(COUNT)
              and r.load(GATE) and r.load(ACTIVE) == ACTIVE, "quiet final expiry")


def exercise(r):
    trial(r, 1, False, 44990)


def sweep(rom):
    for base in (0, 15420, 44990):
        for repeats in (0, 1, 2):
            for gated in (False, True):
                trial(Replay(rom), repeats, gated, base)
                print("PASS: worker", base, repeats, gated, "actions", 1+int(bool(repeats)))


if __name__ == "__main__":
    run("v740", exercise, [], "64 timer returns through a saved resource worker stack")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
