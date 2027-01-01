# SPDX-License-Identifier: GPL-2.0-or-later
"""V691–700. Keep periodic timer work active across the processor timeout."""
from collections import deque
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_startup_ipc_paired_delivery import park, pending
from test_startup_reboot_clock import (AFTER, ALARM, CLOCK, DISPATCH, MASK, LINE_ID, PROP, REGS, STAGES, TICK,
                                       Replay, bulk, check_usb, clock_setup, page, pulse,
                                       stalled, timestamp, until, vector)
from test_startup_worker import ACTIVE, CLOCK as ELAPSED, FREE, NODES, SCRATCH, TIMER
from test_usb_replay import bundle, run, v, verify_v33


class IdleReplay(Replay):
    """Cache the same allowed instruction ranges during long runs of identical ticks."""
    allowed = frozenset()

    def step(self, cpu, pc, size, data):
        if pc not in self.allowed:
            super().step(cpu, pc, size, data)


def periodic(r):
    # Run the two pool setup fragments from the V38 worker fixture.
    cpu = r.cpu
    saved = cpu.context_save()
    page(r, NODES)
    page(r, SCRATCH-4)
    r.code.extend(TIMER)
    for addr, size in ((0x5c8c, 0x98), (0x5c4c, 4)):
        cpu.mem_write(addr, bytes(cpu.mem_read(0xfeeaa720+addr-0x4000, size)))
    for begin, end, steps in (
            (0xfe0ef79e, 0xfe0ef7a4, [(0xfe3f4510, (1600,), NODES)]),
            (0xfe0ef7ca, 0xfe0ef7ce, [])):
        r.pending = deque(steps)
        cpu.reg_write(REGS[0], 0)
        cpu.reg_write(UC_ARM_REG_SP, SCRATCH)
        cpu.emu_start(begin | 1, end, count=2000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == end and not r.pending, "timer setup")
    cpu.context_restore(saved)
    v.require(r.load(0x449c) == 0x80004d35 and not r.load(0x5c90)
              and r.load(FREE+4) == NODES and r.load(FREE) == NODES+49*32
              and r.load(ACTIVE) == ACTIVE, "empty periodic timer pool")


def trial(r, stage, stop, late=None, start=44990, control=False):
    seen, _, waiter = pending(r, stage)
    clock_setup(r)
    periodic(r)
    if isinstance(r, IdleReplay):
        r.allowed = frozenset(pc for a, b in (*r.code, *DISPATCH, *MASK) for pc in range(a, b, 2))
    ticks = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: ticks.append(timestamp(r, CLOCK)),
                   begin=TICK-1, end=TICK-1)
    # Use the integrated V600 deadline. For the long runs choose the first
    # 10 ms boundary after USB release as the observation origin.
    r.store(CLOCK, bulk.stamp(start)[0])
    r.store(CLOCK+4, bulk.stamp(start)[1])
    for ms in range(start+10, 45001, 10):
        pulse(r, ms)
    v.require(not ticks and timestamp(r, ALARM) == bulk.stamp(45005), "before expiry")
    pulse(r, 45010, waiter)
    until(r, waiter[0]+1, AFTER)
    v.require(r.cpu.reg_read(REGS[0]) == 9, "power timeout")
    park(r)
    if control:
        Replay.call(r, 0xfe0f7955, bulk.stamp(46000), None)
    for ms in range(45020, stop+1, 10):
        pulse(r, ms)
        if ms == late:
            vector(r)
        if ms % 1000 == 0 or ms == stop or ms == late:
            check_usb(r)
            stalled(r, int(late is not None and ms >= late))
            alarm = 46000 if control and ms < 46000 else 0
            v.require(timestamp(r, ALARM) == bulk.stamp(alarm) and r.load(ACTIVE) == ACTIVE
                      and timestamp(r, ELAPSED) == (ms-start, 0), "periodic accounting")
    expected = [("controller", PROP)] + ([] if late is None else [("completion", LINE_ID)])
    deadlines = [45010, 46000] if control else [45010]
    v.require(ticks == list(map(bulk.stamp, deadlines)) and seen == expected,
              "startup paths and clock callbacks")


def exercise(r):
    trial(r, "header", 45030, 45020)


def sweep(rom):
    for stage in STAGES:
        stop = 300000
        for late in (None, 180000):
            trial(IdleReplay(rom), stage, stop, late, 15420)
            print("PASS: periodic", stage, late, (stop-15420)//10, "ticks, USB and power suspended")
        trial(IdleReplay(rom), stage, 47000, 45020, control=True)
        print("PASS: extra alarm", stage, "201 ticks, USB and power suspended")


if __name__ == "__main__":
    run("v700", exercise, [], "64 periodic clock comparisons with a late processor interrupt")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
