# SPDX-License-Identifier: GPL-2.0-or-later
"""V68. Follow the callback through its three getters and the output setter."""
from itertools import product

from test_services import Replay
from test_startup_usb_session import (APPLIED, CHECKS, DEPTH, DRAIN, FIRST, HOOK, MODE, MUTEX,
                                      SAVED, SECOND, TARGET, WORK, Session, v)
from test_usb_replay import run

GATE, SECONDARY, THIRD, OUTPUT = 0x7088, 0xcf94, 0x71e0, 0x6f3c
SET_GATE, WRITE, READ = 0xfe480c6a, 0xfe480240, 0xfe480246
LOG, NOTIFY = 0xfe3f4530, 0xfe12b188
ACCESSORS = [(CHECKS[0], SET_GATE+6), (0xfe4808e8, 0xfe4808ea),
             (CHECKS[1], CHECKS[1]+8), (CHECKS[2], CHECKS[2]+6),
             *((pc, pc+2) for pc in (0xfe4786d6, 0xfe477f54, 0xfe477772, 0xfe477258)),
             (WRITE, READ+6)]


def prepare(r):
    for page in (0x6000, 0x7000, 0xc000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(SAVED-4, 0)


def combinations(r):
    prepare(r)
    r.code = [*ACCESSORS, (TARGET, 0xfe13f0e8)]
    for saved, applied, gate, second, third in product((0, 1), repeat=5):
        for addr, value in ((SAVED, saved), (APPLIED, applied), (OUTPUT, 1),
                            (SECONDARY, second), (THIRD, third)):
            r.store(addr, value)
        Replay.call(r, SET_GATE | 1, (gate,), gate)
        v.require(r.load(GATE) == gate, "gate setter")
        for addr, expected in zip(CHECKS, (gate, second, third)):
            Replay.call(r, addr | 1, (), expected)
        forward = saved and applied and not gate
        services = [(LOG, (0x85, 3, None, 0, saved), 0)]
        if forward:
            services.append((NOTIFY, (3, 24, 0, 0), 0))
        Replay.call(r, TARGET | 1, (0,), 0, *services)
        Replay.call(r, READ | 1, (), int(not forward))
        v.require(not r.load(SAVED) and r.load(APPLIED) == (0 if forward else applied)
                  and r.load(GATE) == gate and r.load(SECONDARY) == second
                  and r.load(THIRD) == third, "callback state")


class Forwarding(Session):
    reading = False

    def step(self, cpu, pc, size, data):
        if self.reading and pc in (*CHECKS, WRITE):
            self.access.append(pc)
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def target_controls(self):
        # The inherited manager run finishes with both callback words at zero.
        # Compare a repeated timer delivery with a fresh saved value.
        self.code.extend(ACCESSORS)
        prepare(self)
        self.reading = True
        self.store(SAVED, 1)
        self.store(APPLIED, 1)
        self.store(OUTPUT, 1)
        self.store(SECONDARY, 1)
        self.store(THIRD, 0)
        for turn, (gate, reads, expected) in enumerate((
                (1, [CHECKS[0]], 1), (0, [], 1), (0, [*CHECKS, WRITE], 0))):
            if turn == 2:
                self.store(SAVED, 1)  # Explicit comparison, not a natural state change.
            self.invoke(SET_GATE | 1, gate)
            self.access = []
            start = len(self.effects)
            self.enqueue(8)
            self.slice(WORK | 1, DRAIN)
            v.require(self.load(HOOK) == TARGET+1 and self.targets[-1] == (0, int(turn != 1), 1)
                      and len(self.targets) == 4+turn and self.access == reads, "callback checks")
            v.require(not self.load(SAVED) and self.load(APPLIED) == self.load(OUTPUT) == expected
                      and self.load(GATE) == gate and self.effects[start:] ==
                      ([] if expected else [(NOTIFY, (3, 24, 0, 0))]), "callback result")
            v.require(self.load(FIRST) == self.load(MODE) == 2 and not self.load(SECOND)
                      and not self.load(DEPTH) and self.load(MUTEX+8) == 1, "manager after delivery")
        self.reading = False
        self.checked = True


if __name__ == "__main__":
    run("v68", combinations, [Forwarding],
        "2048 zero-input combinations, 256 notifications and 12 additional manager deliveries")
