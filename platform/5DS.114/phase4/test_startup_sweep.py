# SPDX-License-Identifier: GPL-2.0-or-later
"""V54. Follow the four sample groups, transition selection and alignment checks."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay
from test_startup_defaults import PNG, neutral, snapshot
from test_startup_fpga import (BASE, EVENT, FLAG, FLAGS, LOG, PORT, TAKE, Sequence, bundle,
                               expected_pixels, stock, v, verify_v33)

BLOCK, SAMPLE, TAP = 0xc8040000, 0x22a00, 0xd20bf2a8
REFERENCE, PAIRS = 0xfe74be50, 0xfe74be30
CHECK, AFTER = 0xfe3df8b2, 0xfe3df8c2
SCAN = [(0xfe3df0c0, 0xfe3df462), (0xfe3df50c, 0xfe3df748),
        (0xfe3ddea0, 0xfe3ddf32), (0xfe3de040, 0xfe3de072), (CHECK, AFTER)]


def row(*intervals):
    """One denotes a mismatch. Intervals are zero-based and half open."""
    return bytes(int(any(a <= i < b for a, b in intervals)) for i in range(128))


FLAT = row()
PAIRED = (FLAT, row((50, 60)), FLAT, row((8, 40)))
WINDOW = (row((0, 10), (12, 128)),)*4
MIXED = (row((40, 82)), row((14, 35), (51, 77)), row((14, 58)), row((22, 55)))
# Supplied mismatch patterns, expected filtered rows, (source, paired row,
# midpoint) or None, alignment check inputs, expected success marker.
CASES = {
    "uniform": ((FLAT,)*4, (FLAT,)*4, None, (), 0),
    "edge": ((row((80, 128)),)*4, (row((80, 128)),)*4, None, (), 0),
    "isolated": ((row((0, 63), (64, 128)),)*4, (row((0, 128)),)*4, None, (), 0),
    "wrap": (PAIRED, PAIRED, (3, 1, 24), ("equal",), 1),
    "window": (WINDOW, WINDOW, (3, 1, 11), ("equal",), 1),
    "center": (MIXED, MIXED, (1, 3, 24), ("equal",), 1),
    "retry": (MIXED, MIXED, (1, 3, 24), ("shift", "equal"), 1),
    "failed": (MIXED, MIXED, (1, 3, 24), ("shift", "different", "different"), 0),
}


class Sweep(Sequence):
    scanning = False

    def sequence(self):
        super().sequence()
        self.raw, self.filtered, self.expected, self.checks, self.success = CASES[self.profile_name]
        self.sample_index = 0
        self.attempts = []
        self.choice = None
        self.cleared = self.sample_freed = False
        cpu = self.cpu
        cpu.mem_map(TAP & ~4095, 4096)
        saved = cpu.context_save()
        cpu.context_restore(self.engine)
        original = self.code
        self.code = SCAN
        self.scanning = True
        self.pending = deque()
        try:
            cpu.emu_start(CHECK | 1, AFTER, count=1000000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == AFTER and not self.pending, "event completion")
        finally:
            self.code = original
            self.scanning = False
            cpu.context_restore(saved)
        v.require(self.cleared and self.sample_freed and self.load(BASE+0x70) == self.success and self.load(FLAG) == 1,
                  "alignment marker")

    def sample(self):
        i = self.sample_index
        if i < 512:
            group, pos = divmod(i, 128)
            self.sample_index += 1
            mode = "different" if self.raw[group][pos] else "equal"
        else:
            v.require(self.choice == self.expected and self.choice and len(self.attempts) < len(self.checks),
                      "unexpected alignment check")
            _, group, pos = self.choice
            mode = self.checks[len(self.attempts)]
            if self.attempts:
                adjustment = 5+len(self.attempts)
                v.require((self.load(PORT+0xd0) >> 16) & 31 == adjustment and
                          (self.load(PORT+0x64) >> 20) & 255 == 6+adjustment//2, "alignment adjustment")
            self.attempts.append(mode)
        v.require(self.load(TAP) == pos and self.load(0xd209067c) == self.load(PAIRS+8*group)
                  and self.load(0xd2090680) == self.load(PAIRS+8*group+4)
                  and self.load(BLOCK) == SAMPLE and self.load(BLOCK+4) == 292
                  and self.load(BLOCK+24) == 3, "sample registers")
        self.copy(SAMPLE, REFERENCE, 292)
        if mode == "different":
            self.store(SAMPLE, self.load(SAMPLE) ^ 1)
        if mode == "shift":
            self.copy(SAMPLE+0x70, REFERENCE+0x72, 16)

    def step(self, cpu, pc, size, data):
        if not self.scanning:
            return super().step(cpu, pc, size, data)
        if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
            return  # Inner word comparison and delay loops are in SCAN.
        if pc == AFTER:
            cpu.emu_stop()
            return
        if pc == 0xfe3dd88e:
            self.sample()
            self.pending.extend([(pc, (0xfe74bdb8, 7, 1), 0), (TAKE, (0x301, 1000), 0)])
        elif pc == 0xfe3f44e8:
            self.pending.append((pc, (None, None, None), self.copy))
        elif pc == 0xfe3f4400:
            self.pending.append((pc, (292,), SAMPLE))
        elif pc == 0xfe3f44c8:
            v.require(not self.sample_freed, "duplicate release")
            self.sample_freed = True
            self.pending.append((pc, (SAMPLE,), 0))
        elif pc in (0xfe50f32e, LOG, 0xfe3ddc00):
            self.pending.append((pc, (), 0))
        elif pc == 0xfe3df20a:
            table = cpu.reg_read(UC_ARM_REG_SP)+0x4c
            v.require(self.sample_index == 512 and cpu.mem_read(table, 512) == b"".join(self.raw),
                      "raw sample table")
        elif pc == 0xfe3df288:
            table = cpu.reg_read(UC_ARM_REG_SP)+0x4c
            v.require(cpu.mem_read(table, 512) == b"".join(self.filtered), "filtered sample table")
        elif pc == 0xfe3df2ca:
            # Compare all four transition records against an independent scan.
            desc = cpu.reg_read(UC_ARM_REG_SP)+12
            for i, line in enumerate(self.filtered):
                edges = [n for n in range(1, 128) if line[n] != line[n-1]]
                a, b = (edges+[129, 129])[:2]
                width = b-a if b < 128 else 0
                mid = a+width//2 if width else 129
                addr = desc+16*i
                v.require(cpu.mem_read(addr+8, 5) == bytes((a, mid, b, width, line[0]))
                          and self.load(addr) == int(width and not line[0])
                          and self.load(addr+4) == int(width and line[0]), "transition record")
        elif pc == 0xfe3df33e:
            sp = cpu.reg_read(UC_ARM_REG_SP)
            self.choice = (self.load(sp), self.load(sp+4), cpu.reg_read(REGS[3]))
            v.require(self.choice == self.expected, "group selection")
        elif pc == 0xfe3df8b6:
            v.require(self.choice == self.expected and tuple(self.attempts) == self.checks
                      and cpu.reg_read(REGS[0]) == (0 if self.success else 0xffffffff), "sweep result")
        elif pc == 0xfe3f43c8:
            v.require(self.sample_freed and not self.cleared, "event clear order")
            self.pending.append((pc, (EVENT, 32), 0))
            self.cleared = True
        Replay.step(self, cpu, pc, size, data)


CAPTURES = ("uniform", "center", "retry", "failed")


def check_frames(dest):
    names = {f"v54-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V54 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = marked = samples = 0
    for label in CASES:
        class Probe(Sweep):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            menus += 1
            marked += r.success
            samples += r.sample_index + len(r.attempts)
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v54")
        print("PASS:", label, "16 starts, selection", r.choice, "checks", len(r.attempts))
    v.require((menus, marked, samples) == (128, 64, 65664), "sweep coverage")
    if dest:
        check_frames(dest)
    print("PASS: 128 verified menus, 64 marked successes, 65536 samples and 128 alignment checks")
    print("LIMIT: supplied data, controller, wait and queue results. The task runs at a controlled pause.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
