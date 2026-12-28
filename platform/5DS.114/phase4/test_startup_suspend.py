# SPDX-License-Identifier: GPL-2.0-or-later
"""V35. Follow the V34 nested assertion through a DryOS context switch."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_dispatch import CURRENT, SLOT, TRAMPOLINE
from test_post import mask
from test_services import STACK, STOP
from test_startup_assert import (Boundary, DIAGNOSTIC, FAULTS, FLAGS, RegisteredAssertion,
                                 RW, SEQ, TASK, bundle, stock, v, verify_v33, words)

INDEX = TASK >> 1
POOL = 0x310000
OWNER, OTHER = POOL + 84*(INDEX-1), POOL
RUN, TOP = POOL+0x4000, POOL+0x6000
FIRST, SECOND = RUN+8*0x19, RUN+8*0x1a
RETURN = 0xfe0ef036


class Suspended(RegisteredAssertion):
    def initial_steps(self):
        steps = super().initial_steps()
        v.require([pc for pc, _, _ in steps[-3:]] == [0xfe3f4430, 0x1c80, 0x80000d58],
                  "V34 assertion boundary changed")
        # Keep the package hook and the sequencer identity. Supply two runnable
        # task records and a fresh second stack. Do not supply the selection.
        cpu = self.cpu
        cpu.mem_map(POOL, TOP-POOL, RW)
        v.require(self.load(SLOT) == self.s["my_task_dispatch_hook"] and
                  self.load(SEQ+8) == TASK and not self.load(CURRENT+4), "wrong task setup")
        self.store(0x467c, POOL)
        self.store(0x46b0, INDEX)
        self.store(CURRENT, OWNER)
        cpu.mem_write(CURRENT+8, words(RUN, FIRST, RUN+0x400))
        for task, row, index in ((OWNER, FIRST, INDEX), (OTHER, SECOND, 1)):
            cpu.mem_write(row, words(task, task))
            self.store(task+8, (row-RUN)//8)
            self.store(task+48, task)
            self.store(task+64, index)
        self.store(OWNER+12, 0xfe0fce89)
        self.store(OWNER+16, SEQ)
        self.store(OWNER+28, STACK-0x2800)
        self.store(OWNER+32, 0x2800)
        self.store(OTHER+80, TOP-64)
        cpu.mem_write(TOP-8, words(TRAMPOLINE, 0xf3))
        mask(self, False)
        self.code.extend([(0xfe3f4430, 0xfe3f4434), (0x2164, 0x2180), (0x1c80, 0x1c84),
                          (0x2120, 0x2138), (0x80000f50, 0x80000f64),
                          (0x80000d14, 0x80000da6), (0x80001632, 0x80001670),
                          (0x8000099c, 0x80000a46), (0x8000085e, 0x80000876),
                          (0x800008ee, 0x800008f2), (0x80002688, 0x800026e0),
                          (0x8000703c, 0x80007040), (0x80007044, 0x80007048),
                          (0xfe27da0c, 0xfe27da22), (0x80006e0e, 0x80006e18),
                          (0xfe27d9c4, 0xfe27d9f0)])
        # Run both task-ID lookups, including the one before name resolution.
        return [s for s in steps[:-3] if s[0] != 0xfe3f4430]

    def step(self, cpu, pc, size, data):
        if pc == 0xfe0ef032:
            self.handler_sp = cpu.reg_read(UC_ARM_REG_SP)
        if pc == (TRAMPOLINE & ~1) and self.load(CURRENT) == OTHER:
            saved = self.load(OWNER+80)
            v.require(cpu.reg_read(UC_ARM_REG_SP) == TOP and
                      self.load(CURRENT+12) == SECOND and self.load(SECOND) == OTHER and
                      cpu.mem_read(FIRST, 8) == bytes(8) and self.load(OWNER+64) == INDEX and
                      cpu.mem_read(OWNER+73, 1) == b"\x02" and STACK-0x2800 <= saved < STACK-64 and
                      self.load(saved+56) == 0xfe27d9c4 and self.load(0x4548) == 1 and
                      self.load(SEQ+32) == 0x208 and not self.posts, "wrong suspension state")
            raise Boundary
        super().step(cpu, pc, size, data)

    def resume_control(self, entry=0x80000d15, identity=INDEX):
        # This call is an explicit counterfactual. No assertion path was
        # observed requesting it. Use the actual saved sequencer stack.
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_R0, identity)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(entry, RETURN, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == RETURN and cpu.reg_read(UC_ARM_REG_R0) == 0
                  and cpu.reg_read(UC_ARM_REG_SP) == self.handler_sp
                  and self.load(CURRENT) == OWNER and self.load(CURRENT+12) == FIRST
                  and cpu.mem_read(FIRST, 8) == words(OWNER, OWNER)
                  and cpu.mem_read(OWNER+73, 1) == b"\0" and self.load(0x4548) == 1
                  and self.load(SEQ+32) == 0x208 and not self.posts, "wrong resume control")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for fault, thumb, ten in product(FAULTS, FLAGS, FLAGS):
        for zero in ((False,) if fault == "manager" else FLAGS):
            class Probe(Suspended):
                failure, ten_first, clear = fault, ten, zero

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, 0, True)
            except Boundary:
                expected = [0x2da, 0x1f2] if fault == "manager" else [0x38, 0x38]
                v.require(r.lines == expected and r.load(CURRENT) == OTHER and
                          (fault == "manager" or r.cpu.mem_read(DIAGNOSTIC, 16) ==
                           words(1, 0x80030002, 4, 29)), "wrong nested assertion")
            else:
                raise AssertionError("missing task switch")
            r.resume_control()
            print("SUSPENDED then externally resumed:", fault, thumb, ten, zero)
            runs += 1
    v.require(runs == 20, "incomplete failure matrix")
    print("PASS: 20 sequencer suspensions, 20 forced resumes to the assertion handler")
    print("LIMIT: modeled failures, task records and second stack. No observed recovery trigger.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
