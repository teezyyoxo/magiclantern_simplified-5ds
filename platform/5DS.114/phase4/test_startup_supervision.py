# SPDX-License-Identifier: GPL-2.0-or-later
"""V38. Check ordinary timer IRQs during startup suspension and idle."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_startup_heap import StartupHeap
from test_startup_reset import (Boundary, CURRENT, END, ERROR_KEY, FAULTS, FIRST, FLAGS, IDLE,
                                OTHER, OWNER, RW, SECOND, STACK, Stalled, THIRD, WAIT, bundle,
                                stock, v, verify_v33)
from test_startup_worker import ACTIVE, Clock, LINE, SCRATCH, STOP


class Supervised(Clock, Stalled):
    allow = StartupHeap.allow

    def initial_steps(self):
        steps = super().initial_steps()
        for page in (LINE, 0xd4013000, 0x1a000):
            self.cpu.mem_map(page, 4096, RW)
        self.copy(0x44b0, 0xfeeaa720+0x44b0-0x4000, 8)
        self.start_clock()
        self.code.extend([(0xfe0f7954, 0xfe0f795c), (0x80001bbe, 0x80001bf4)])
        # Positive control for the independent DryOS deadline callback.
        # Supply a deadline at 50 ms with an empty kernel timer list.
        self.copy(0x4688, 0xfeeaa720+0x4688-0x4000, 12)
        v.require(not self.load(0x468c), "expected empty deadline queue")
        self.deadlines = []
        self.call(0xfe0f7955, (0, 50000000), None)
        return steps

    def step(self, cpu, pc, size, data):
        if pc == 0x80001bbe:
            self.deadlines.append(self.ticks+1)
        if pc == WAIT+2 and self.line and not self.load(0x44d0):
            cpu.emu_stop()
            return
        super().step(cpu, pc, size, data)

    def check_panic_slot(self):
        # Only after the observation window, use the replay stop address
        # to distinguish the alternate branch from V37's default loop.
        cpu = self.cpu
        v.require(not self.load(0x44c0), "panic hook already installed")
        with self.allow((0xfe25244c, 0xfe252454)):
            cpu.reg_write(UC_ARM_REG_SP, SCRATCH)
            cpu.reg_write(UC_ARM_REG_R0, STOP | 1)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            cpu.emu_start(0xfe25244d, STOP, count=20)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not cpu.reg_read(UC_ARM_REG_R0)
                      and self.load(0x44c0) == STOP | 1, "panic registration")
            cpu.reg_write(UC_ARM_REG_LR, 0)
            cpu.emu_start(0xfe2523f1, STOP, count=20)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and cpu.reg_read(UC_ARM_REG_SP) == SCRATCH
                      and not cpu.reg_read(UC_ARM_REG_LR), "panic selection")

    def exercise(self, count):
        cpu = self.cpu
        self.parked()
        saved = self.load(OWNER+80)
        frame = bytes(cpu.mem_read(saved, STACK-saved))
        with self.ticking():
            # Supply an interruptible SVC context for the running second
            # task. Restore its entry registers before V37's exception.
            context = cpu.context_save()
            for _ in range(count):
                self.pulse()
                v.require(self.load(CURRENT) == OTHER and self.load(CURRENT+12) == SECOND,
                          "unexpected task selection")
                self.no_progress()
            cpu.context_restore(context)
            self.parked()
            self.attempt("task")
            other_sp = self.load(OTHER+80)
            second = bytes(cpu.mem_read(other_sp, END-4096-other_sp))
            for _ in range(count):
                # Let each interrupt return immediately after WFI, then
                # execute the idle branch back to the wait instruction.
                cpu.reg_write(UC_ARM_REG_PC, (WAIT+2) | 1)
                self.pulse(resume=WAIT+2)
                cpu.emu_start((WAIT+2) | 1, WAIT, count=5)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and cpu.reg_read(UC_ARM_REG_SP) == END
                          and self.load(CURRENT) == IDLE and self.load(CURRENT+12) == THIRD,
                          "idle did not return to wait")
                self.no_progress()
        v.require(self.ticks == count*2 and self.load(ACTIVE) == ACTIVE and not self.load(0x5cb0)
                  and self.load(OWNER+80) == saved and cpu.mem_read(saved, STACK-saved) == frame
                  and self.load(OTHER+80) == other_sp and cpu.mem_read(other_sp, len(second)) == second
                  and all(cpu.mem_read(t+73, 1) == b"\x02" for t in (OWNER, OTHER))
                  and all(cpu.mem_read(row, 8) == bytes(8) for row in (FIRST, SECOND))
                  and self.deadlines == [5] and not self.load(0x44a8) and not self.load(0x44ac)
                  and self.requested == [ERROR_KEY] and not self.registered, "suspension changed")
        self.check_panic_slot()


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = total = 0
    for fault, thumb, ten in product(FAULTS, FLAGS, FLAGS):
        for zero in ((False,) if fault == "manager" else FLAGS):
            class Probe(Supervised):
                failure, ten_first, clear = fault, ten, zero

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, 0, True)
            except Boundary:
                r.exercise(2500 if runs == 0 else 110)
            else:
                raise AssertionError("missing nested suspension")
            runs += 1
            total += r.ticks
            print("PASS:", fault, thumb, ten, zero, r.ticks, "timer interrupts")
    v.require((runs, total) == (20, 9180), "supervision coverage")
    print("PASS: 20 suspensions, 20 idle waits, 9180 timer IRQs without startup progress")
    print("LIMIT: synthetic timer inputs and tasks. Independent hardware reset remains untested.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
