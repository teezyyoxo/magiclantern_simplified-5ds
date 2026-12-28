# SPDX-License-Identifier: GPL-2.0-or-later
"""V35. Compare overlapping group-2 notices at four startup boundaries."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_heap import LOG, PM_TASK, STAGE
from test_startup_queue import (FLAGS, HANDLE, IRQ, NativeQueue, POST, Q, RECV, SEQ,
                                bundle, stock, v, verify_v33, words)
from test_v12 import LOCK as LOCK_STEPS

READ, LOCK, RELEASED, RETURNED = 0xfe0fd02e, 0xfe0fd044, 0xfe0fd05e, 0xfe465d7a
SECOND_STACK = 0x311000
MASK = [(0xfe3f4440, 0xfe3f4444), (0xfe3f4448, 0xfe3f444c), (0x186e, 0x1876),
        (0x1ada, 0x1aee), (0xfe333994, 0xfe3339b8)]


class Measured(Exception):
    """Stop at the next wait or just before a repeated call to stage one."""


class Overlap(NativeQueue):
    overlapping = False
    consuming = False

    def step(self, cpu, pc, size, data):
        if self.consuming and pc == 0xfe0fce98:
            v.require(not cpu.reg_read(UC_ARM_REG_R0) and self.load(cpu.reg_read(UC_ARM_REG_SP)+4) == 1,
                      "worker received the wrong stage")
            self.received.append(1)
            return
        if self.consuming and pc == 0xfe0fceec and len(self.received) == 3:
            cpu.emu_stop()
            return
        if self.overlapping:
            if self.pause_at == pc:
                cpu.emu_stop()
                return
            if pc == 0xfe0fd04e:
                v.require(cpu.reg_read(UC_ARM_REG_CPSR) & IRQ, "unmasked update")
                self.prior.append(self.load(SEQ+32))
            if pc == POST:
                v.require(cpu.reg_read(UC_ARM_REG_R0) == HANDLE and
                          cpu.reg_read(UC_ARM_REG_R1) == 1 and not self.load(SEQ+32),
                          "unexpected overlap post")
                return
            if pc == 0xfe0fd066:
                v.require(not cpu.reg_read(UC_ARM_REG_R0), "overlap post rejected")
                self.depths.append(self.load(Q+16) >> 16)
                return
            if pc == RETURNED:
                self.results.append(cpu.reg_read(UC_ARM_REG_R0))
        super().step(cpu, pc, size, data)

    def run_notifier(self):
        # V34 has just drained kind 13 and received bit 0x200. Preserve
        # the real mask and sent flag across both calls on separate stacks.
        cpu, pm = self.cpu, self.manager_addr
        self.overlapping = True
        self.depths, self.results, self.prior = [], [], []
        check = (LOG, (0, 2), 0)
        match = (LOG, (0, 3), 0)
        missed = (LOG, (0, 22), 0)

        def submit(slot):
            return STAGE, (PM_TASK, pm, 10, self.buffer+20*slot, 20), 0

        with self.allow(*MASK):
            self.pending = deque([check, match])
            self.pause_at = self.interleave
            cpu.emu_start(0xfe465d3f, STOP, count=1000)
            self.pause_at = None
            v.require(cpu.reg_read(UC_ARM_REG_PC) == self.interleave and
                      not cpu.reg_read(UC_ARM_REG_CPSR) & IRQ and not self.load(0x5118)
                      and self.load(SEQ+32) == (8 if self.interleave in (READ, LOCK) else 0)
                      and list(self.pending) == ([match] if self.interleave == READ else []),
                      "wrong interruption point")
            first = cpu.context_save()
            second_kind = 14-self.event_kind
            self.pending = deque([check, match if self.load(SEQ+32) else missed, submit(1)])
            for reg, value in zip(REGS, (2, second_kind, 0, 0)):
                cpu.reg_write(reg, value)
            cpu.reg_write(UC_ARM_REG_SP, SECOND_STACK)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            self.store(SECOND_STACK, 0)
            cpu.emu_start(0xfe465d3f, STOP, count=1000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending and
                      cpu.reg_read(UC_ARM_REG_SP) == SECOND_STACK and self.load(0x5118) == 1,
                      "nested notice did not return")
            cpu.context_restore(first)
            self.pending = deque(([missed] if self.interleave == READ else []) + [submit(2)])
            cpu.emu_start(self.interleave | 1, STOP, count=1000)
        self.overlapping = False
        double = self.interleave == LOCK
        replies = [0, 3] if self.interleave == READ else [0, 0] if double else [3, 0]
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and cpu.reg_read(UC_ARM_REG_SP) == STACK
                  and not self.pending and not cpu.reg_read(UC_ARM_REG_CPSR) & IRQ and
                  self.results == replies and self.prior == ([8, 0] if double else [8])
                  and self.depths == ([1, 2] if double else [1]), "wrong completion history")
        v.require(self.load(SEQ+28) == self.load(0x5118) == 1 and not self.load(SEQ+32)
                  and not self.load(0x4934) and not self.load(0x4914) and self.load(pm+24) == 2
                  and cpu.mem_read(self.buffer+20, 40) ==
                  words(2, second_kind, 0, 0, 0, 2, self.event_kind, 0, 0, 0), "notice order")
        self.consuming = True
        self.advance(1, self.file_setup())
        v.require(self.received == [0, 1] and self.load(Q+16) == 10+(int(double) << 16) and
                  self.load(SEQ+28) == 2 and self.load(SEQ+32) == 0x102080, "first stage-one pass")
        if double:
            # No additional completion. Let the waiting worker read its own
            # next word. Inspect the selected function without calling it.
            cpu.context_restore(self.stage_context)
            cpu.mem_write(self.stage_top-4096, self.stage_stack)
            self.pending = deque([(LOG, (0, 5), 0), *LOCK_STEPS])
            cpu.emu_start(RECV, STOP, count=1000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fceec and not self.pending and
                      self.received == [0, 1, 1] and self.load(SEQ+28) == 3 and
                      self.load(SEQ+32) == 0xc00 and cpu.reg_read(UC_ARM_REG_R5) == self.stock_stage,
                      "unexpected repeated stage selection")
        v.require(self.load(Q+16) == 10, "extra queued word")
        raise Measured


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    counts = {}
    for point in (READ, LOCK, RELEASED, RETURNED):
        class Probe(Overlap):
            interleave = point

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                count = len(r.depths)
                counts[count] = counts.get(count, 0)+1
                print("OBSERVED:", hex(point), pool, thumb, ten, kind, r.prior, r.depths)
            else:
                raise AssertionError("missing overlap observation")
    v.require(counts == {1: 48, 2: 16}, "incomplete overlap matrix")
    print("PASS: 48 single and 16 duplicate stage-one deliveries to the queue")
    print("LIMIT: forced overlap. No evidence of concurrent callers on the camera.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
