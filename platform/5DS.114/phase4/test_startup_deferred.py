# SPDX-License-Identifier: GPL-2.0-or-later
"""V50. Check the last FileMgr owner against stage-three completion."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0

from test_services import REGS, STACK

from test_startup_defaults import GIVE, TAKE
from test_startup_heap import FREE, PM_TASK
from test_startup_later import (CREATE, FLAGS, FM, FM_TASK, LOG, SEQ, STAGE, Later,
                                bundle, expected_pixels, stock, v, verify_v33)
from test_startup_owners import LAST

JOB, TOKEN = 0x350000, 0x350040
CONSTRUCTOR = 0xfe461f58


class Deferred(Later):
    def advance(self, index, services):
        if index == 3:
            self.cpu.mem_map(JOB, 4096)
            self.copy(0x4bb4, 0xfeeaa720+0x4bb4-0x4000, 0x60)
            self.record = self.load(self.nodes[LAST][0][0]+4)-28
            v.require(not self.load(0x4bb8) and not self.load(self.record+8)
                      and not self.load(self.record+24), "early owner")
        super().advance(index, services)

    def step(self, cpu, pc, size, data):
        if pc == CONSTRUCTOR:
            v.require(self.pending.popleft()[0] == pc, "service order")
            self.code.extend([(0xfe461f48, 0xfe461fee), (0xfe46605c, 0xfe4660d4)])
            self.pending.extendleft(reversed([
                (LOG, (0xee, 3), 0), (0xfe3f43f8, (None, 1), 0x170),
                (0xfe3f43f8, (None, 1), 0x172), (0xfe3f43f8, (None, 0), 0x174),
                (CREATE, (0, 16), 0x176), (0xfe3f4478, (None, 23, 0, 0xfe461a47, 0), 0x178),
                (0xfe3f4510, (32,), JOB), (0xfe3f4528, (JOB+28, 0x4be4, 4), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 0, JOB, 32), 0)]))
        if pc == 0xfe5a7d28 and cpu.reg_read(UC_ARM_REG_R0) == LAST:
            v.require(tuple(cpu.reg_read(r) for r in REGS) == (LAST, FM, self.record+4, 4),
                      "late callback")
            self.pending.appendleft((STAGE, (FM_TASK, FM, 1, LAST, self.record+4), 0))
            return
        super().step(cpu, pc, size, data)

    def run_stage(self, start):
        # Pause just after the constructor to service its actual packet. Other
        # stage-three clients stay at the V49 boundaries.
        if self.received == [0, 1, 2] and self.scenario == "early":
            cpu = self.cpu
            cpu.emu_start(start, 0xfe0f0f8c, count=5000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0f0f8c and not self.file_queue, "early pause")
            context, pending = cpu.context_save(), self.pending
            saved = bytes(cpu.mem_read(STACK-4096, 4100))
            self.deliver_owner()
            cpu.context_restore(context)
            cpu.mem_write(STACK-4096, saved)
            self.pending = pending
            start = 0xfe0f0f8d
        super().run_stage(start)

    def signal(self, mask):
        super().signal(mask)
        if mask == 0x4080 and self.scenario != "early":
            self.deliver_owner()

    def deliver_owner(self):
        v.require(self.load(SEQ+28) == 4 and self.load(SEQ+32) == (0x4080 if self.scenario == "early" else 0)
                  and not self.file_queue and self.load(JOB+28) == self.load(0x4be4) == 1,
                  "delivery stage")
        v.require(self.load(JOB) == LAST and self.load(JOB+20) == 0xfe461f49 and self.load(JOB+24) == 4
                  and self.load(0x4bb8) == 1 and not self.load(0x4be8), "registration packet")
        self.call(0xfe465ab9, (self.manager_addr, 0, JOB, 32), self.machine_addr,
                  (0xfe3f4528, (self.record+4, JOB+28, 4), self.copy), (0xfe3f4510, (24,), TOKEN),
                  (0xfe3f3e0c, (0xee, 3), 0), (FREE, (JOB,), 0))
        v.require(self.load(0x4be8) == self.load(self.record+24) == TOKEN
                  and list(self.file_queue) == [(FM, 1, LAST, self.record+4)]
                  and self.load(self.record+4) == 1, "late owner")
        early = self.scenario == "early"
        state, bits = (2, 0x4080) if early else (3, 0)
        previous = self.completions.copy()
        self.in_file = True
        self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, TAKE,
                  (LOG, (0x24, 2, None, 1), 0), GIVE)
        self.in_file = False
        v.require(self.load(self.file+28) == state and self.load(SEQ+32) == bits
                  and self.posts == ([] if early else [4]) and previous == self.completions,
                  "late notification changed completion")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    starts = 0
    for order, when, drive in product(("early", "after"), ("early", "between"), ("normal", "released")):
        class Probe(Deferred):
            scenario, timing, mode = order, when, drive

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            v.require(r.load(0x4be8) == TOKEN and not r.file_queue
                      and r.completions[-1] == (0xfe31ec17, 0x80), "stage-three result")
            r.finish_start(pixels)
            starts += 1
        print("PASS:", order, when, drive, "16 starts")
    v.require(starts == 128, "stage-three coverage")
    print("PASS: 128 verified menus, late property delivered on either side of message three")
    print("LIMIT: supplied interleaving, drive readiness, task services and allocations.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
