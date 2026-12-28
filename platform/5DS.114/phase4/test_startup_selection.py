# SPDX-License-Identifier: GPL-2.0-or-later
"""V47. Select the captured group-2 record and exercise the group-zero callbacks."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP

from test_services import REGS, STACK
from test_startup_lookup import (CHANGE, COUNT, FLAGS, FM, FM_TASK, HEAD, KEY, LOG, LOOKUP, PAGE,
                                 PROVIDER, READ, RW, SEQ, STAGE, SUBSCRIBER, VALUE, Defaults, Lookup,
                                 Measured, bundle, expected_pixels, stock, v, verify_v33, words)

BASE, SELECTED = 0xfdf60000, 0xfdf9e000
OTHER, FIRST, SECOND = PROVIDER+0x100, CHANGE+0x100, CHANGE+0x200
REGISTRY, HANDLERS = PROVIDER+0x200, PROVIDER+0x220
SELECT = [(0xfe0ef9aa, 0xfe0ef9ca), (0xfe46c376, 0xfe46c3b8), (0xfe46c1c2, 0xfe46c288),
          (0xfe33fbfa, 0xfe33fc24), (0xfe33fe48, 0xfe33fe4c), (0xfe469cec, 0xfe469e8e),
          (0xfe469868, 0xfe4698a6), (0xfe4699a2, 0xfe4699f0), (0xfe469a3a, 0xfe469a3e),
          (0xfe469c8c, 0xfe469cce)]
REGISTER = [(0xfe0ef660, 0xfe0ef6a0), (0xfe0ef24c, 0xfe0ef288), (0xfe46c6bc, 0xfe46c71c)]


class Selection(Lookup):
    scenario = "first"
    scanning = False

    def initial_messages(self):
        Defaults.initial_messages(self)
        cpu = self.cpu
        cpu.mem_map(PROVIDER, 0x4000, RW)
        cpu.mem_map(BASE, 0x40000, UC_PROT_READ)
        self.copy(BASE, BASE+0x2000000, 0x40000)
        cpu.mem_write(HEAD, words(HEAD, HEAD))
        self.store(0x5164, 0x196)
        self.scans, self.reads, self.handled, self.requests, self.replies = [], {}, [], [], []
        self.keys = [self.load(0xfe745478+4*i) for i in range(37)]
        self.keys = [k for k in self.keys if k < 0x80000000]
        self.code.extend(LOOKUP + [(0xfe31c7aa, 0xfe31c80c)])
        self.routes()
        self.select()
        with self.allow((READ, READ+2)):
            self.call(READ | 1, (2, CHANGE, CHANGE+4), 1, (LOG, (2, 6), 0))
        if self.scenario != "missing":
            self.attach()
        else:
            self.key2 = None

    def descriptor(self, addr):
        return [(0xfe3f4510, (60,), addr), (0xfe3f44e8, (addr+52, None, 4), self.copy),
                (0xfe3f4440, (), 0), (0xfe3f4448, (0,), 0)]

    def select(self):
        # Re-enter the setup block with the two sizes from the caller.
        # Only the recorded mirror is mapped, read-only. No media backend.
        cpu = self.cpu
        saved = cpu.context_save()
        cpu.reg_write(UC_ARM_REG_SP, STACK-16)
        cpu.reg_write(UC_ARM_REG_R4, 0x451c)
        cpu.reg_write(UC_ARM_REG_R5, 0x2000)
        cpu.reg_write(UC_ARM_REG_R6, 0x20000)
        steps = self.descriptor(PROVIDER)
        steps.insert(1, (0xfe3f43f0, (8192,), PAGE))

        def transfer(handle, dst, src, length):
            self.copy(dst, src, length)
            return 0

        steps.append((0xfe2d2202, (None, PAGE, SELECTED, 0x1264), transfer))
        self.pending = deque(steps)
        self.scanning = True
        with self.allow(*SELECT):
            cpu.emu_start(0xfe0ef9ab, 0xfe0ef9d6, count=5000)
        self.scanning = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0ef9d6 and not self.pending
                  and self.load(0x455c) == PROVIDER and self.load(HEAD+4) == PROVIDER+40
                  and self.scans == [(BASE, 0xffff), (SELECTED+8192, 0xffffffff)]
                  and self.load(PROVIDER+16) == SELECTED and self.load(PROVIDER+20) == BASE
                  and self.load(PROVIDER+24) == PAGE and self.load(PROVIDER+52) == 0x2000000
                  and self.load(PAGE+8) == 0x2000000 and self.load(COUNT-8) == KEY
                  and self.load(COUNT) <= 9999, "active record selection")
        cpu.context_restore(saved)

    def routes(self):
        # The caller chooses both identifiers and callbacks. Supply an
        # empty class-4 registry, its lock and two allocation results.
        cpu = self.cpu
        saved = cpu.context_save()
        cpu.mem_write(REGISTRY, words(self.load(0xfea021a4), REGISTRY+4, REGISTRY+4, 0))
        previous = self.load(0x53c4), self.load(0x53cc)
        self.store(0x53c4, REGISTRY)
        self.store(0x53cc, 0x198)
        self.pending = deque()
        for i in range(2):
            self.pending.extend([(0x8000702c, (64, 1, None, 0x4006+i), 0),
                                 (0x8000700c, (0x198, 0), 0), (LOG, (0, 1, None, 0x4006+i), 0),
                                 (0xfe3f4510, (20,), HANDLERS+20*i), (0x80007004, (0x198,), 0)])
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        with self.allow((0xfe0ef8ca, 0xfe0ef8e2), (0xfe3f4270, 0xfe3f4274),
                        (0x80003416, 0x800034be), (0x80006f2c, 0x80006f30), (0xfe49fec8, 0xfe49ff80)):
            cpu.emu_start(0xfe0ef8cb, 0xfe0ef8e2, count=2000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0ef8e2 and not self.pending
                  and self.load(REGISTRY+12) == 2 and self.load(REGISTRY+8) == HANDLERS
                  and self.load(HANDLERS+4) == HANDLERS+20
                  and cpu.mem_read(HANDLERS+8, 12) == words(0xfe0ef661, 0x4006, 0)
                  and cpu.mem_read(HANDLERS+28, 12) == words(0xfe0ef24d, 0x4007, 0), "group-zero routes")
        self.store(0x53c4, previous[0])
        self.store(0x53cc, previous[1])
        cpu.context_restore(saved)

    def attach(self):
        # Input to the two group-zero callbacks is external to this image.
        # Supply small, distinct records, including an empty section.
        callbacks = [
            (self.load(HANDLERS+8), FIRST, (0xfe0fcff6, (self.load(0x4520), 16), 0)),
            (self.load(HANDLERS+28), SECOND, (0xfe466466, (0xfe0fe459,), 0))]
        if self.scenario == "reverse":
            callbacks.reverse()
        for index, (entry, page, tail) in enumerate(callbacks):
            # FileMgr reads a word at payload offset 32. Keep the first
            # word zero so that a mistaken base-word read cannot pass.
            field = 61 if page == FIRST else 71
            body = () if index == 0 and self.scenario == "second" else (2, 44, *([0]*8), field)
            length = 28+4*len(body)
            self.cpu.mem_write(page, words(0, length, 0, length-8, 0, length-16, *body, 0xffff))
            with self.allow(*REGISTER):
                original = self.code
                try:
                    # Observe the outgoing signal without running startup a second time.
                    self.code = [(a, b) for a, b in original if not a <= tail[0] < b]
                    self.call(entry, (page, length), None, *self.descriptor(OTHER+64*index),
                              (LOG, (0x8b, 3), 0), tail)
                finally:
                    self.code = original
            v.require(self.load(OTHER+64*index+24) == page and self.load(OTHER+64*index+52) == 0,
                      "group-zero registration")
        self.key2 = (SECOND if self.scenario in ("second", "reverse") else FIRST)+32
        with self.allow((READ, READ+2)):
            self.call(READ | 1, (2, CHANGE, CHANGE+4), 0)
        v.require((self.load(CHANGE), self.load(CHANGE+4)) == (self.key2, 36), "key 2 provider")

    def step(self, cpu, pc, size, data):
        if self.scanning and pc == 0xfe469868:
            self.scans.append(tuple(cpu.reg_read(r) for r in REGS[1:3]))
        if pc == READ and cpu.reg_read(REGS[0]) == 2 and self.pending and self.pending[0][0] == READ:
            self.pending.popleft()
            if cpu.reg_read(REGS[1]) == 0xc398:
                if not self.key2:
                    self.pending.appendleft((LOG, (2, 6), 0))
            elif not self.key2:
                v.require(self.pending.popleft()[:2] == (SUBSCRIBER, (2, FM, VALUE, 4)), "miss subscriber")
                self.pending.extendleft(reversed([(LOG, (2, 6), 0), (LOG, (1, 6, None, 2), 0)]))
            return
        if pc == SUBSCRIBER and cpu.reg_read(REGS[0]) == 2:
            addr, args, _ = self.pending.popleft()
            v.require(addr == pc and args == (2, FM, VALUE, 4)
                      and tuple(cpu.reg_read(r) for r in REGS) == (2, FM, self.key2, 36), "key 2 delivery")
            self.defaults.append(2)
            self.pending.appendleft((STAGE, (FM_TASK, FM, 1, 2, self.key2), 0))
            return
        super().step(cpu, pc, size, data)

    def deliver(self):
        super().deliver()
        v.require(self.load(0xc398) == (self.key2 or 0), "stage-two key 2 destination")

    def check_file(self):
        keys = [k for k in self.keys if k != 2 or self.key2]
        v.require(len(self.reads) == 22 and self.reads[KEY] == COUNT and self.defaults == keys,
                  "selected defaults")
        while self.file_queue:
            self.dispatch_file()
        field = {None: 0, FIRST+32: 61, SECOND+32: 71}[self.key2]
        v.require(self.load(FM+0x1fc) == field, "key 2 field")
        messages = [(FM, 1, k, self.reads.get(k, self.key2)) for k in keys if k != 0x2070004]
        pair = [(FM, 0, 0, 0), (FM, 2, 0xfe0f15bd, 0x2000)]
        late = self.timing == "late"
        order = pair+messages+[(FM, 1, KEY, COUNT)] if late else messages+pair
        calls = [] if late else [(0xfe31d1c7, 0x80)]
        self.remaining = 0x80 if late else 0
        v.require(self.handled == order and self.completions == calls+[(0xfe31eac9, 0x2000)]
                  and len(self.requests) == int(late)
                  and self.load(SEQ+32) == 0x100000 | self.remaining, "selection completion")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name, when in product(("first", "second", "reverse", "missing"), ("early", "late")):
        class Probe(Selection):
            scenario, timing = name, when

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(when == "late" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(when == "early", "premature startup")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, when, "16 starts, selected mirror 0xfff9e000")
    v.require((complete, held) == (64, 64), "selection coverage")
    print("PASS: 128 starts, 64 verified menus and 64 pending 0x80")
    print("LIMIT: supplied group-zero data, allocator, copy service and schedules. No media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
