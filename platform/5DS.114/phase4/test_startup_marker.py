# SPDX-License-Identifier: GPL-2.0-or-later
"""V55. Observe the alignment marker across two isolated sweeps and diagnostic calls."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS
from test_startup_sweep import (AFTER, BASE, CASES as PATTERNS, CHECK, FLAG, FLAGS, PNG, SCAN,
                                Sweep, bundle, expected_pixels, neutral, snapshot, stock, v, verify_v33)

MARK, STREAM = BASE+0x70, 0x1b570
CASES = {
    "acquire": ("uniform", "center"),
    "repeat": ("center", "center"),
    "flat": ("center", "uniform"),
    "failed": ("center", "failed"),
    "filtered": ("center", "isolated"),
    "unset": ("uniform", "failed"),
}


class Marker(Sweep):
    watching = False

    def sequence(self):
        self.profile_name, second = CASES[self.profile_name]
        super().sequence()
        cpu = self.cpu
        before = self.load(MARK)
        self.raw, self.filtered, self.expected, self.checks, self.success = PATTERNS[second]
        self.choice = None
        self.attempts, self.access, self.output = [], [], []
        self.sample_index = self.log_count = self.flushes = 0
        self.cleared = self.sample_freed = False
        saved = cpu.context_save()
        original = self.code
        cpu.context_restore(self.engine)
        hook = cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, self.observe_marker,
                            begin=MARK, end=MARK+3)
        self.code = SCAN
        self.watching = self.scanning = True
        self.pending = deque()
        try:
            # Re-enter the task at the same event check with device RAM
            # retained. The second event and dispatch time are supplied.
            cpu.emu_start(CHECK | 1, AFTER, count=1000000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == AFTER and not self.pending, "repeat sweep")
        finally:
            self.watching = self.scanning = False
            self.code = original
            cpu.hook_del(hook)
            cpu.context_restore(saved)
        self.check_marker(before)

    def observe_marker(self, cpu, access, address, size, value, data):
        v.require(address == MARK and size == 4, "marker access size")
        self.access.append((cpu.reg_read(UC_ARM_REG_PC),
                            value if access == UC_MEM_WRITE else self.load(MARK)))

    def step(self, cpu, pc, size, data):
        if self.watching:
            if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
                return
            if 0xfe465788 <= pc < 0xfe4657a8:
                if pc == 0xfe465788:
                    self.caller = cpu.reg_read(UC_ARM_REG_LR) & ~1
                    self.fmt = cpu.reg_read(REGS[0])
                return
            if pc == 0xfe127850:
                args = cpu.reg_read(REGS[2])
                v.require(args == cpu.reg_read(UC_ARM_REG_SP)+20 and self.flushes == self.log_count,
                          "format arguments")
                self.output.append((self.caller, self.load(args) if self.caller == 0xfe3df26c else None))
                self.pending.append((pc, (STREAM, self.fmt, args), 0))
                self.log_count += 1
            elif pc == 0xfe1277d4:
                self.pending.append((pc, (STREAM,), 0))
                self.flushes += 1
        super().step(cpu, pc, size, data)

    def check_marker(self, before):
        reads = [(0xfe3df228, before)]+([(0xfe3df25c, before)]*126+[(0xfe3df276, before)])*4
        writes = [(0xfe3df742, 1)] if self.success else []
        v.require(self.access == reads+writes and self.load(MARK) == (before | self.success)
                  and self.cleared and self.sample_freed and self.load(FLAG) == 1, "marker lifetime")
        expected = []
        if before:
            expected.append((0xfe3df234, None))
            for line in self.filtered:
                expected.extend((0xfe3df26c, value) for value in line[1:127])
                expected.append((0xfe3df282, None))
        v.require(self.output == expected and self.log_count == self.flushes == 509*before,
                  "diagnostic calls")


CAPTURES = ("acquire", "repeat", "failed", "unset")


def check_frames(dest):
    names = {f"v55-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V55 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = marked = calls = 0
    for label in CASES:
        class Probe(Marker):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            marked += r.load(MARK)
            calls += r.log_count
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v55")
        print("PASS:", label, "16 starts, second success", r.success, "diagnostic calls", r.log_count)
    v.require((menus, marked, calls) == (96, 80, 32576), "marker coverage")
    if dest:
        check_frames(dest)
    print("PASS: 96 verified menus, 192 sweeps, 80 final markers and 32576 diagnostic calls")
    print("LIMIT: supplied second dispatch, samples, queues, formatter and flush. No external output.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
