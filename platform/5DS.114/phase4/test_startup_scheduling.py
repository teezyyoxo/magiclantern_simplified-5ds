# SPDX-License-Identifier: GPL-2.0-or-later
"""V55. Submit real short and row-transfer wrappers during a scheduler-driven sweep."""
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R6,
                               UC_ARM_REG_R7, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_drain import (AFTER, BASE, BLOCK, COMMAND, CURRENT, DMA, END, EVENT, EXTRA,
                                FREE, MORE, OWNER, PORT, REFERENCE, REQUESTS, SAMPLE,
                                SLOT, SWITCH, VERDICT, Followup, Measured, Pipeline,
                                bundle, stock, v, verify_v33)
from test_startup_pipeline import IDLE

SIDE1, SIDE2, RESERVE = (COMMAND+44*i for i in (2, 3, 4))
ROW_BUFFER = COMMAND+0xd00
DRIVE_STOP, ROW_STOP = 0xfe2bfb98, 0xfe2f1972
EXTRA_CODE = [(0xfe2bfb7e, DRIVE_STOP), (0xfe2f1960, ROW_STOP),
              (0xfe3de2a8, 0xfe3de440), (0xfe3de5bc, 0xfe3de612),
              (0xfe3dee64, 0xfe3def28), (0xfe3def4c, 0xfe3def9e),
              (0xfe3dd5de, 0xfe3dd5e6), (0xfe3dfa7e, 0xfe3dfcfe)]
SHORT, FIRST, SECOND = 4, 1, 2
MODES = {FIRST: 2, SECOND: 4}
# Submission indices, synchronous request (always last), expected callback order.
CASES = {
    "reverse": (((0, SECOND), (256, FIRST), (511, SHORT)), None, (SHORT, FIRST, SECOND)),
    "short": (((0, SHORT),), SHORT, (SHORT,)),
    "drive": (((0, SHORT),), SHORT, (SHORT,)),
    "sector": (((0, FIRST),), FIRST, (FIRST,)),
    "rows": (((0, FIRST),), FIRST, (FIRST,)),
    "residual": (((0, SECOND), (256, SHORT), (511, FIRST)), FIRST, (SHORT, FIRST, SECOND)),
    "mixed": (((0, SECOND), (256, SHORT), (511, FIRST)), FIRST, (SHORT, FIRST, SECOND)),
}


class Schedule(Followup):
    tracking = False

    def blocked(self):
        self.sector = self.profile_name == "sector"
        self.drive = self.profile_name == "drive"
        self.request = (0xfe74bde0, 26, 0) if self.drive else REQUESTS[-1]
        self.response = 0 if self.drive else 0xb0b
        self.posts_at, self.sync, self.order = CASES[self.profile_name]
        self.residual = self.profile_name == "residual"
        self.clear_ms = 1580 if self.residual else 1578
        self.reinitializing = False
        self.restarts, self.clear_sites = [], []
        self.profile_name = "early"
        self.queue_order, self.times, self.sent_at = [], [], []
        self.active = self.cleared = self.resumed = None
        self.wait_args = []
        self.pending_bits = self.sample_index = 0
        with self.allow(*EXTRA, *MORE, *EXTRA_CODE):
            Pipeline.blocked(self)

    def inject(self, pc, *args):
        # Replace only the last sample's supplied interrupt status.
        # The subsequent row interrupts still have normal status.
        if self.tracking and self.residual and pc == 0xfe3dfdd7 and self.sample_index == 511:
            self.store(BLOCK+20, 2)
        return super().inject(pc, *args)

    def expected_result(self, kind):
        if kind == SHORT:
            return self.response
        return int(kind == FIRST and self.residual)

    def step(self, cpu, pc, size, data):
        if not self.tracking:
            return Pipeline.step(self, cpu, pc, size, data)
        if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
            return  # Same allowlisted comparison and delay loops as V54.
        if pc in (END, DRIVE_STOP, ROW_STOP):
            cpu.emu_stop()
            return
        if pc == 0xfe3de23c:
            v.require(self.load(FREE+16) >> 16 == 31, "short pool")
            return
        if pc == 0xfe3de3fa:
            self.clear_sites.append((self.now, self.active, self.load(BASE+20)))
        if pc == 0xfe3de0a6:
            self.reinitializing = True
            self.restarts.append((self.now, self.load(BASE+20)))
        if pc == 0xfe3de13e:
            v.require(self.reinitializing and cpu.reg_read(REGS[0]) == 17, "ready response")
            self.reinitializing = False
        if pc == VERDICT:
            v.require(not cpu.reg_read(REGS[0]) and self.load(EVENT+8) == 32 | self.pending_bits
                      and not self.queue_order, "queue changed during sampling")
            self.sample_index += 1
        if pc == AFTER:
            v.require(self.sample_index == 512 and self.load(EVENT+8) == self.pending_bits, "sample clear")
            v.require(self.load(BASE+20) == self.residual, "flag after sweep")
            self.cleared = self.now
        if pc in (0xfe3de286, 0xfe3def7c):
            self.wait_args.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
        if pc in (0xfe3df90c, 0xfe3dfae0, 0xfe3dfc4e):
            self.active = {0xfe3df90c: SHORT, 0xfe3dfae0: FIRST, 0xfe3dfc4e: SECOND}[pc]
            v.require(self.cleared == self.clear_ms and self.active == self.order[len(self.queue_order)]
                      and self.load(EVENT+8) == self.pending_bits, "service order")
            v.require(self.load(BASE+20) == (self.residual and self.active != SECOND),
                      "flag at service")
            if self.active == SHORT:
                ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
                pair = self.load(ptr+4)
                v.require((self.load(ptr), pair & 65535, pair >> 16) == self.request,
                          "short request arguments")
                return
            width, count = (512, 1) if self.sector else (64, 2)
            v.require(tuple(cpu.reg_read(r) for r in REGS) == (ROW_BUFFER, width, count, MODES[self.active]),
                      "row request arguments")
        if pc in (0xfe3dd5dc, 0xfe3dd5d4, 0xfe3dd5de):
            expected = 0xfe3dd5dc
            if self.active == self.sync:
                expected = 0xfe3dd5d4 if self.sync == SHORT else 0xfe3dd5de
            v.require(self.active and pc == expected and cpu.reg_read(REGS[0]) ==
                      self.expected_result(self.active), "request callback")
            v.require(self.load(BASE+20) == (self.residual and self.active == SHORT),
                      "flag at callback")
            self.queue_order.append(self.active)
            self.pending_bits &= ~self.active
            self.times.append(self.now)
            self.active = None
        Pipeline.step(self, cpu, pc, size, data)

    def submit(self, kind):
        cpu = self.cpu
        synchronous = kind == self.sync
        v.require(self.load(CURRENT) == OWNER and self.load(SLOT+24) == DMA, "submission point")
        top = STACK-24576
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, top)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        if kind == SHORT:
            entry = 0xfe3de25f if synchronous else 0xfe3de1d9
            if self.drive:
                entry = 0xfe2bfb7f
            args = (0, 0, 0, 0) if self.drive else (*self.request, 0)
            self.store(top, 0)
        else:
            entry = 0xfe3def4d if synchronous else 0xfe3def01
            args = (ROW_BUFFER, 64, 2, MODES[kind])
            self.store(top, 0xfe3dd5dd)
            self.store(top+4, 0)
        if self.sector:
            # Supply the caller's saved parameters at its argument setup.
            entry = 0xfe2f1961
            self.store(top+0x20, ROW_BUFFER)
            self.store(top+12, MODES[kind])
            cpu.reg_write(UC_ARM_REG_R6, 0)
            cpu.reg_write(UC_ARM_REG_R7, 1)
        for reg, val in zip(REGS, args):
            cpu.reg_write(reg, val)
        pc = self.execute_slice(entry)
        self.sent_at.append(self.now)
        self.pending_bits |= kind
        queue = {SHORT: COMMAND, FIRST: SIDE1, SECOND: SIDE2}[kind]
        v.require(self.load(EVENT+8) == 32 | self.pending_bits and self.load(queue+16) >> 16 == 1,
                  "queue selection")
        if synchronous:
            v.require(pc == SWITCH and self.load(CURRENT) == IDLE and len(self.wait_args) == 1
                      and self.wait_args[0][1] == (5000 if kind == SHORT else 60000), "caller wait")
            self.task_contexts[OWNER] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        else:
            v.require(pc == STOP and self.load(CURRENT) == OWNER, "async post")

    def run_dma(self):
        v.require(self.load(CURRENT) == DMA, "DMA ready")
        pc = self.execute_slice(self.start_task(DMA), END)
        if pc == SWITCH:
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
        return pc

    def finish_caller(self):
        v.require(self.sync in self.queue_order and self.resumed is None, "caller wake order")
        stop = DRIVE_STOP if self.drive else ROW_STOP if self.sector else STOP
        v.require(self.execute_slice(self.start_task(OWNER), stop) == stop and
                  self.cpu.reg_read(REGS[0]) == self.expected_result(self.sync),
                  "caller result")
        self.resumed = self.now

    def verify_stop(self):
        Pipeline.verify_stop(self)
        cpu = self.cpu
        if not any(lo <= 0xd4010000 <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(0xd4010000, 4096)
        self.supplied[0xfe3f44c8] = ((SAMPLE,), 0)
        self.supplied[0xfe3f3e0c] = ((), 0)
        self.tracking = True
        posts = dict(self.posts_at)
        self.copy(SAMPLE, REFERENCE, 292)
        pc = SWITCH
        for _ in range(1060):
            if pc == END:
                break
            v.require(pc == SWITCH, "request boundary")
            if self.next_irq is not None:
                if self.sample_index in posts:
                    self.submit(posts.pop(self.sample_index))
                response = self.response if self.active == SHORT else 0
                self.store(PORT+52, (17 if self.reinitializing else response) << 8)
                self.deliver(False)
            else:
                v.require(self.load(SLOT+48) == DMA, "block wait")
                self.deliver(True)
            pc = self.run_dma()
            if self.sync and self.sync in self.queue_order and self.resumed is None and pc == SWITCH:
                v.require(self.load(CURRENT) == OWNER, "caller ready at next wait")
                self.finish_caller()
        v.require(pc == END and not posts and self.load(EVENT+8) == 0
                  and tuple(self.queue_order) == self.order and self.load(COMMAND+16) == 32
                  and self.load(FREE+16) == 32+(32 << 16)
                  and self.load(SIDE1+16) == self.load(SIDE2+16) == 8
                  and self.load(RESERVE+16) == 8+(8 << 16), "queue drain")
        if self.sync and self.resumed is None:
            self.tracking = False
            v.require(self.execute_slice(END | 1) == SWITCH and self.load(CURRENT) == OWNER,
                      "caller selected after queue scan")
            self.tracking = True
            self.finish_caller()
        self.tracking = False
        restarts = [(1578, 1), (1589, 0)] if self.residual else []
        sites = [(1589, FIRST, 1)] if self.residual else []
        v.require(self.restarts == restarts and self.clear_sites == sites and not self.reinitializing
                  and not self.load(BASE+20), "queued error cleanup")
        # Three controller operations for mode 2 and seven for mode 4
        # (including the second queue's preliminary transfer), plus one
        # block signal for each. The short request needs one controller.
        # Each local reinitialization adds a two-ms readiness transaction.
        expected = []
        t = self.clear_ms
        for kind in self.order:
            t += {SHORT: 2, FIRST: 9 if self.residual else 7, SECOND: 15}[kind]
            expected.append(t)
        resume = expected[self.order.index(self.sync)] if self.sync else None
        v.require(self.sent_at == [42+3*i for i, _ in self.posts_at] and self.times == expected
                  and self.resumed == resume and len(self.wait_args) == int(bool(self.sync)),
                  "callback timing")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = callbacks = resumed = 0
    for label in CASES:
        class Probe(Schedule):
            profile_name = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                callbacks += len(r.times)
                resumed += int(r.resumed is not None)
            else:
                raise AssertionError("missing schedule observation")
        print("PASS:", label, "2 starts, posts", r.sent_at, "queues", r.queue_order,
              "callbacks", r.times, "caller resumed", r.resumed, "restarts", r.restarts)
    v.require((runs, callbacks, resumed) == (14, 26, 12), "request coverage")
    print("PASS: 14 sweeps, 26 callbacks, 12 synchronous returns and all pools restored")
    print("LIMIT: supplied caller entry and priority, task contexts, data and interrupt schedule.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
