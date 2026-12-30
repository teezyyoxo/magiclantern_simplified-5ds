# SPDX-License-Identifier: GPL-2.0-or-later
"""V88. Trace fresh and retained flag values through the queued bus."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_fpga import INNER, PORT
from test_startup_usb_access_budget import (ACCESS, DELETE, DRIVER, READ, STATUS, TAKE, WRITE,
                                            accesses, issue)
from test_startup_usb_bus_worker import Bus, segment
from test_startup_usb_flag_owners import BOTH, READY, REPLY
from test_usb_replay import run, v


def flags(r, seed, fault):
    bus = Bus(r)
    cpu = r.cpu
    top = STACK-4096
    cpu.reg_write(UC_ARM_REG_SP, top)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    # Start with the last register read in the transmit tail. Model writes
    # with no new return data by omitting their controller interrupts.
    for reg, value in zip(REGS, (READ, 13, 0)):
        cpu.reg_write(reg, value)
    segment(r, ACCESS+1, INNER, issue(r, 70, READ, 0x8e, 0))
    bus.service(70, (READ, 0x8e, 0, seed), None)
    segment(r, INNER+1, STOP, [(TAKE, (70, 5000), 0), (DELETE, (70,), 0)])
    v.require(cpu.reg_read(REGS[0]) == seed and r.load(PORT+52) == seed << 8, "prior read")
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    tail = seed & ~0x100
    for reg, value in zip(REGS, (WRITE, 13, tail)):
        cpu.reg_write(reg, value)
    segment(r, ACCESS+1, INNER, issue(r, 71, WRITE, 0x8e, tail))
    missing = fault == "missing"
    bus.service(71, (WRITE, 0x8e, tail, 0), "missing" if missing else None)
    segment(r, INNER+1, STOP, [(TAKE, (71, 5000), 0), (DELETE, (71,), 0)])
    v.require(r.load(PORT+52) == (seed << 8 if missing else 0), "return port after write")
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    cpu.reg_write(UC_ARM_REG_SP, top)
    entry, calls, seen = STATUS+1, [], []
    plan = list(accesses(2, 0))
    if missing and not (seed & READY):
        plan.insert(0, (READ, 0x99, 0, seed))
    if missing and seed != BOTH:
        plan.insert(-6, (READ, 0x99, 0, seed))
    suppressed = int(missing)
    for i, (op, index, value, expected) in enumerate(plan):
        handle = 80+i
        segment(r, entry, INNER, [*calls, *issue(r, handle, op, index, value)])
        event = None
        if op == READ and index == 0x99:
            # Only suppress the first sample in each of the two polls.
            phase = int(any(x[0] == WRITE for x in plan[:i]))
            if not seen or seen[-1][0] != phase:
                event = fault
            if event == "missing":
                expected = seed if not phase or seed & READY else READY
            seen.append((phase, event, expected))
        elif missing and op == WRITE and seen[-1][0] == 0:
            event = "missing"
        suppressed += int(event == "missing")
        bus.service(handle, (op, index, value, expected), event)
        segment(r, INNER+1, INNER+4, [(TAKE, (handle, 5000), 0)])
        entry, calls = INNER+5, [(DELETE, (handle,), 0)]
    segment(r, entry, STOP, calls)
    v.require(r.load(DRIVER+28) == 2 and r.load(DRIVER) == 1 and cpu.reg_read(REGS[0]) == 0
              and bus.interrupts == 2+len(plan)-suppressed, "status and interrupt count")
    return [value for _, _, value in seen]


def exercise(r):
    for event in (None, "error"):
        v.require(flags(r, 0, event) == [READY, REPLY], "delivered samples")
    for seed in (0, REPLY):
        v.require(flags(r, seed, "missing") == [seed, READY, READY, REPLY], "both rechecked")
    v.require(flags(r, BOTH, "missing") == [BOTH, BOTH], "retained both")
    v.require(flags(r, READY, "missing") == [READY, READY, REPLY], "reply rechecked")


if __name__ == "__main__":
    run("v88", exercise, [], "384 queued status decisions with six return-port histories")
