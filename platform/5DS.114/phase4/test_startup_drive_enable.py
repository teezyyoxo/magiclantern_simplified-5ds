# SPDX-License-Identifier: GPL-2.0-or-later
"""V59. Keep the first drive's enable word live across worker commands."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_marker_reset import FIRST, SOURCE, startup_copy
from test_startup_reuse import (CASES, CAPTURES, DEVICE, FLAGS, LOG, PNG, REGS, SHORT, Reuse,
                                Replay, bundle, expected_pixels, neutral, snapshot, stock,
                                v, verify_v33)
from test_startup_sector_recovery import ENABLED, END, PORT, START

DELAY = 0xfe307548
PIN_ON, PIN_OFF = 0xd0002, 0xc0003


class Enable(Reuse):
    powering = False

    def record(self, cpu, kind, address, size, value, data):
        self.power_writes.append((cpu.reg_read(UC_ARM_REG_PC), address, size, value))

    def step(self, cpu, pc, size, data):
        if self.powering:
            if START <= pc < 0xfe2bfc0c:
                if pc in (START, END):
                    if not self.later_work:
                        v.require(self.pending.popleft()[0] == pc, "initial drive start")
                    self.cycles.append((pc, self.load(ENABLED)))
                return
            if pc in (SHORT, DELAY, LOG) and START <= (cpu.reg_read(UC_ARM_REG_LR) & ~1) < 0xfe2bfc0c:
                if pc == SHORT:
                    self.transfers.append(tuple(cpu.reg_read(r) for r in REGS[:3]))
                if pc == DELAY:
                    self.power_delays.append(cpu.reg_read(REGS[0]))
                self.pending.appendleft((pc, (), 0))
                return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def command(self, kind):
        super().command(kind)
        self.power_states.append((kind, self.load(ENABLED), self.load(PORT)))

    def check_file(self):
        cpu = self.cpu
        page = PORT & ~4095
        allocated = not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions())
        if allocated:
            cpu.mem_map(page, 4096)
        original = self.load(ENABLED), self.load(PORT)
        self.copy(ENABLED, SOURCE+ENABLED-FIRST, 4)
        v.require(not self.load(ENABLED), "initialized enable")
        self.power_writes, self.cycles, self.transfers, self.power_delays, self.power_states = [], [], [], [], []
        hooks = [cpu.hook_add(UC_HOOK_MEM_WRITE, self.record, begin=a, end=a+3) for a in (ENABLED, PORT)]
        self.powering = True
        try:
            super().check_file()
            self.verify_power()
        finally:
            self.powering = False
            for handle in hooks:
                cpu.hook_del(handle)
            self.store(ENABLED, original[0])
            self.store(PORT, original[1])
            if allocated:
                cpu.mem_unmap(page, 4096)

    def verify_power(self):
        order = [(START, 0), (START, 1), (END, 1), (START, 0)]
        steps = ("duplicate", "rebind", "failed", "again").index(self.profile_name)+1
        expected = order[:steps]
        writes, transfers, delays = [], [], []
        for entry, _ in expected:
            if entry == START:
                writes.extend([(0xfe2bfb9c, PORT, 4, PIN_ON), (0xfe2bfbd8, ENABLED, 4, 1)])
                transfers.extend((0xfe74bde0, 26, n) for n in (0, 0x1000, 0x1300, 0x300))
                delays.extend([1, 50, 30])
            else:
                writes.extend([(0xfe2bfbf6, PORT, 4, PIN_OFF), (0xfe2bfc08, ENABLED, 4, 0)])
                transfers.extend([(0xfe74bde0, 26, 0x200), (0xfe74be1c, 1, 0)])
        flags = {1: [1], 2: [1, 1], 3: [1, 0, 0], 4: [1, 0, 0, 0, 1]}[steps]
        states = [(cmd, flag, PIN_ON if flag else PIN_OFF)
                  for cmd, flag in zip(CASES[self.profile_name], flags)]
        v.require(self.cycles == expected and self.power_states == states, "enable lifetime")
        v.require(self.power_writes == writes and self.power_delays == delays
                  and self.transfers == transfers, "start and stop sequence")

def check_frames(dest):
    names = {f"v59-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V59 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    startup_copy(data[0])
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = commands = setups = 0
    for label in CASES:
        class Probe(Enable):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            commands += len(r.recorded)
            setups += len(r.before_clear)
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v59")
        print("PASS:", label, "16 starts, power calls", len(r.cycles), "later states", r.power_states)
    v.require((menus, commands, setups) == (64, 176, 128), "reuse coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 176 later commands and 128 setups with enable tracking")
    print("LIMIT: supplied later requests, service replies and delays. No physical drive.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
