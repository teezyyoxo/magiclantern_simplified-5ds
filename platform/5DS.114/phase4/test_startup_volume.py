# SPDX-License-Identifier: GPL-2.0-or-later
"""V49. Count FileMgr traffic with selected serial owners already installed."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_SP

from test_services import REGS, STACK
from test_startup_defaults import COMPLETE, FM, FM_TASK, GIVE, KEY, LOG, SYNC, TAKE, VALUE
from test_startup_dispatch import (FLAGS, FQUEUE, SEQ, STAGE, Dispatch, Measured, bundle,
                                   expected_pixels, stock, v, verify_v33)
from test_startup_heap import StartupHeap
from test_startup_presence import TABLE

INDEX, RECORD, OWNER = 0x350000, 0x351000, 0x352000
ROWS = {21: 0x80040002, 23: 0x8000001d, 24: 0x8000001e, 25: 0x8000001f, 26: 0x80040001,
        105: 0x80000020, 106: 0x80000021, 107: 0x80000022}


class Volume(Dispatch):
    queued_defaults = 22+len(ROWS)
    count_position = 25

    def initial_messages(self):
        super().initial_messages()
        cpu = self.cpu
        saved = cpu.context_save()
        self.extra, self.depths = {}, []
        self.code.append((0xfe31c944, 0xfe31cba0))
        self.store(0xa350, INDEX)
        cpu.mem_map(INDEX, 0x3000)
        cpu.reg_write(UC_ARM_REG_SP, STACK-32)
        cpu.reg_write(UC_ARM_REG_R6, TABLE)
        cpu.reg_write(UC_ARM_REG_R7, 0xa33c)
        # Visit only the matching four-byte rows in the two loops.
        with self.allow((0xfe2debec, 0xfe2dec10), (0xfe2dec9e, 0xfe2decd4),
                        (0xfe350a5a, 0xfe350b1c), (0xfe350f3c, 0xfe350f4a)):
            groups = [(0xfe2debed, 0xfe2dec0c, (i,)) for i in ROWS if i < 101]
            groups.append((0xfe2dec9f, 0xfe2decd4, (105, 106, 107)))
            for start, end, rows in groups:
                self.pending = deque()
                for i in rows:
                    key, row = ROWS[i], TABLE+16*i
                    rec, owner = RECORD+36*i, OWNER+24*i
                    v.require(self.load(row+8) == key, "owner key")
                    self.extra[key] = rec+4
                    self.pending.extend([(0xfe3f4510, (36,), rec), (0xfe3f4528, (rec+4, row+12, 4), self.copy),
                                         (0xfe3f4510, (24,), owner)])
                cpu.reg_write(UC_ARM_REG_R4, rows[0])
                cpu.emu_start(start, end, count=5000)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == end and not self.pending, "incomplete owner loop")
        cpu.context_restore(saved)
        for i, key in ROWS.items():
            ptr = self.extra[key]
            v.require(self.load(INDEX+4*i) == self.load(ptr+20) == OWNER+24*i
                      and self.load(ptr-4) == key and self.load(ptr+4) == 4
                      and self.load(ptr) == self.load(TABLE+16*i+12), "owner record")

    def previous_clients(self):
        if not self.nodes:
            self.nodes = {k: [] for k in self.extra}
            StartupHeap.previous_clients(self)

    def observe(self, cpu, pc, size, event):
        if event == "default" and cpu.reg_read(REGS[0]) == ROWS[23]:
            v.require(not self.load(cpu.reg_read(REGS[2])), "power default")
            return
        super().observe(cpu, pc, size, event)

    def step(self, cpu, pc, size, data):
        # Bound the other subscriber to the shared defaults.
        if pc == 0xfe0f0590 and cpu.reg_read(REGS[0]) in self.extra:
            key = cpu.reg_read(REGS[0])
            self.pending.appendleft((pc, (key, 0, self.extra[key], 4), 0))
        if pc == 0xfe5a7d28 and cpu.reg_read(REGS[0]) in self.extra:
            key, owner, ptr, length = (cpu.reg_read(reg) for reg in REGS)
            v.require((owner, ptr, length) == (FM, self.extra[key], 4), "owner delivery")
            self.pending.appendleft((STAGE, (FM_TASK, FM, 1, key, ptr), 0))
            return
        if self.native and pc == 0xfe5a7d9c:
            self.depths.append(self.load(FQUEUE+16) >> 16)
        super().step(cpu, pc, size, data)

    def extra_steps(self, key, pos):
        level = 2 if key in (ROWS[23], ROWS[24]) else 3
        steps = [(LOG, (0x24, level), 0)]
        if key == ROWS[21] and pos == 2:
            steps.extend([(0xfe3fb3d8, (), 0), (LOG, (0x24, 5), 0), (0xfe3fb3f6, (), 0)])
        return steps

    def expected_batch(self):
        keys = [self.load(0xfe745478+4*i) for i in range(37)]
        return [(FM, 1, k, self.extra.get(k, VALUE)) for k in keys
                if (k < 0x80000000 or k in self.extra) and k != SYNC]

    def check_file(self):
        batch = self.expected_batch()
        pair = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        pos = self.cut or 0
        v.require(list(self.file_queue) == pair[:pos]+batch+pair[pos:] and batch[self.count_position][2] == KEY
                  and self.depths == list(range(pos, pos+self.queued_defaults)), "burst order")
        while self.file_queue:
            _, kind, key, _ = self.file_queue[0]
            if kind == 1 and key in self.extra:
                self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, TAKE, *self.extra_steps(key, pos), GIVE)
            else:
                self.dispatch_file()
        self.remaining = 0x80 if pos == 2 else 0
        v.require(self.load(FM+0x60) == 2, "selected index")
        calls = [] if self.remaining else [(0xfe31d1c7, 0x80)]
        v.require(self.completions == calls+[(0xfe31eac9, 0x2000)]
                  and self.load(SEQ+32) == 0x100000 | self.remaining, "burst completions")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name in ("normal", "masked", "before", "between", "after"):
        class Probe(Volume):
            scenario = name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(name == "after" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(name != "after", "unexpected completion")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, "16 starts, 40 worker entries, depth before count", r.depths[r.count_position])
    v.require((complete, held) == (64, 16), "traffic coverage")
    print("PASS: 80 starts, 64 verified menus and 16 pending 0x80")
    print("LIMIT: reconstructed task pool, captured sends, supplied traffic and explicit dispatch controls.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
