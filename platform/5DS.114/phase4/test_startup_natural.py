# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Follow device initialization and the later FileMgr drive constructor together."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_services import REGS, Replay
from test_startup_fpga import (CASES, CODE, FLAG, FLAGS, Sequence, bundle, expected_pixels,
                               stock, v, verify_v33)
from test_startup_presence import DEVICE, DRIVE, NODE, ROOT, ROUTE, SLOT, TYPES, Presence

REGISTER = 0xfe46e86a
INIT = 0xfe3e0314


class Natural(Sequence):
    observing = False
    registering_drive = False

    def produce(self):
        self.observing = True
        self.path, self.signals_seen, self.native_skips = [], [], []
        super().produce()

    def enter_drive(self, cpu):
        v.require(self.pending.popleft() == (REGISTER, (0x24, 28, DRIVE), 0)
                  and tuple(cpu.reg_read(r) for r in REGS[:3]) == (0x24, 28, DRIVE),
                  "FileMgr drive registration")
        if not any(lo <= SLOT <= hi for lo, hi, _ in cpu.mem_regions()):
            cpu.mem_map(SLOT, 4096)
        self.caller_state = self.pending, self.code, cpu.reg_read(UC_ARM_REG_LR) & ~1
        # Use V47's registration services. Run the actual device initializer
        # against the flag left by the earlier device worker.
        self.pending = deque(call for call in Presence.setup(self) if call[0] != INIT)
        self.code = [*ROUTE, *TYPES, *CODE]
        self.registering_drive = True

    def step(self, cpu, pc, size, data):
        if self.observing:
            if pc == REGISTER:
                self.enter_drive(cpu)
            if pc in (INIT, 0xfe3e07a0, 0xfe0ee85c, REGISTER, 0xfe2f2062, 0xfe3e03f2):
                self.path.append((pc, self.load(FLAG)))
            if pc in (0xfe3e07a0, 0xfe3e0284):
                self.signals_seen.append(cpu.reg_read(REGS[1]))
            if pc == 0xfe3e03f2:
                self.native_skips.append(cpu.reg_read(UC_ARM_REG_LR))
        if self.registering_drive:
            if pc != self.caller_state[2]:
                return Replay.step(self, cpu, pc, size, data)
            v.require(not self.pending and self.load(ROOT) == NODE and self.load(NODE+16) == DEVICE
                      and self.load(ROOT+4) == SLOT and not cpu.reg_read(REGS[0]), "drive constructor")
            self.pending, self.code, _ = self.caller_state
            self.registering_drive = False
        super().step(cpu, pc, size, data)

    def check_path(self):
        v.require(self.path == [(INIT, 0), (0xfe3e07a0, 0), (0xfe0ee85c, 1),
                               (REGISTER, 1), (0xfe2f2062, 1), (INIT, 1), (0xfe3e03f2, 1)],
                  "startup order")
        v.require(self.signals_seen == [32] and self.native_skips == [0xfe2f2069]
                  and self.load(FLAG) == 1 and not self.registering_drive, "sample guard")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = signals = 0
    for label in CASES:
        class Probe(Natural):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.finish_start(pixels)
            runs += 1
            signals += len(r.signals_seen)
        print("PASS:", label, "16 starts, initializer entries 2, sample posts", len(r.signals_seen))
    v.require((runs, signals) == (80, 80), "natural path coverage")
    print("PASS: 80 verified menus, 160 initializer entries and 80 sample posts")
    print("LIMIT: ordered startup fixture, supplied task launch, service results and interrupts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
