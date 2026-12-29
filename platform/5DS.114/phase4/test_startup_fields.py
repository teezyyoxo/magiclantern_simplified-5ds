# SPDX-License-Identifier: GPL-2.0-or-later
"""V50. Follow the kind-13 fields shared by the startup file subscribers."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_SP

from test_services import REGS
from test_startup_owners import (FLAGS, FM, INDEX, LOG, ROWS, SEQ, START, Defaults, Measured, Owners,
                                bundle, expected_pixels, stock, v, verify_v33)
from test_startup_volume import ROWS as DRIVES

BODY = INDEX+0x800
TARGETS = {**{(1, code): DRIVES[i] for code, i in zip((32, 33, 34, 35, 36, 37, 55, 44),
                                                     (23, 24, 25, 105, 106, 107, 26, 21))},
           **{(3, i+7): ROWS[i] for i in (5, 6, 7)}}


class Fields(Owners):
    decoding = False
    copies = 0
    drive_values = (1, 1, 1)
    presence_values = (0, 0, 0)
    status_values = (1, 1, 1)
    file_mode = 0

    @property
    def shared_count(self):
        return 1+self.copies

    @property
    def queued_defaults(self):
        return 35+len(TARGETS)*self.copies

    def initial_messages(self):
        super().initial_messages()
        # Check the descriptor pairs for kind 14 and the group-one
        # codes for kind 0. Neither list includes these kind-13 fields.
        for i in range(60):
            addr = 0xfe9fb930+12*i
            v.require((self.load(addr+4), self.load(addr+8)) not in TARGETS, "kind 14 overlap")
        for i in range(32):
            v.require((1, self.load(0xfe9fb6fc+8*i)) not in TARGETS, "kind 0 overlap")
        self.decode(1)
        v.require(not self.depths and not self.shared, "pre-registration traffic")

    def register_subscriber(self):
        super().register_subscriber()
        if not self.early:
            return
        self.decode(self.copies)

    def decode(self, count):
        saved = self.native
        self.native = self.decoding = True
        pm = self.manager_addr
        with self.allow(*START, (0xfe34efb8, 0xfe34f0bc), (0xfe2e1350, 0xfe2e1406),
                        (0xfe34d714, 0xfe34d8b2)):
            for _ in range(count):
                self.resolved, self.publications, self.offsets = [], [], []
                # V52 also varies presence, the two-byte status fields and mode.
                status = b"".join(n.to_bytes(2, "big") for n in self.status_values)
                self.cpu.mem_write(BODY, bytes(3)+bytes(self.presence_values)+status
                                   +bytes((self.file_mode, 0, 2))+bytes(5)
                                   +bytes(self.drive_values)+bytes(16))
                Defaults.call(self, 0xfe34efb9, (pm, BODY), None,
                              (0xfe3f44e8, (None, 0xfe9fb7f8, 312), self.copy),
                              (0xfe3f43c0, (BODY,), 0), (LOG, (1, 3), 0), (LOG, (1, 3), 0), limit=30000)
                v.require(self.resolved == list(TARGETS) and self.publications ==
                          [(pc, key) for key in TARGETS.values() for pc in (0xfe34d820, 0xfe34d714)],
                          "kind 13 publications")
                # The three two-byte fields advance R4 once before update.
                v.require(self.offsets == [3, 4, 5, 7, 9, 11, 12, 14, 20, 21, 22], "field positions")
                v.require([self.load(self.extra[k]) for k in TARGETS.values()] ==
                          [*self.presence_values, *self.status_values, self.file_mode, 2, *self.drive_values],
                          "decoded owner values")
        self.native, self.decoding = saved, False

    def step(self, cpu, pc, size, data):
        if self.decoding:
            if pc == 0xfe2e1350:
                pair = cpu.reg_read(REGS[3]), self.load(cpu.reg_read(UC_ARM_REG_SP))
                # Bound the other 15 lookups and their publication calls.
                if pair not in TARGETS:
                    self.store(cpu.reg_read(REGS[0]), BODY+64)
                    cpu.reg_write(REGS[0], 0)
                    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                    return
                self.resolved.append(pair)
            if pc in (0xfe34d820, 0xfe34d714):
                key = cpu.reg_read(REGS[1])
                if not key:
                    cpu.reg_write(REGS[0], self.machine_addr)
                    cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                    return
                if pc == 0xfe34d820:
                    self.offsets.append(cpu.reg_read(UC_ARM_REG_R4)-BODY)
                self.publications.append((pc, key))
        super().step(cpu, pc, size, data)

    def extra_steps(self, key, pos):
        steps = super().extra_steps(key, pos)
        # Once drive index two was selected, an identical selection
        # returns early inside the same pair of service calls.
        if key == DRIVES[21] and pos == 2 and self.load(FM+0x60) == 2:
            steps.remove((LOG, (0x24, 5), 0))
        return steps

    def expected_batch(self):
        return super().expected_batch()+[(FM, 1, key, self.extra[key]) for key in TARGETS.values()]*self.copies


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    held = menus = 0
    for schedule, repeats in (("normal", 0), ("normal", 1), ("normal", 2),
                              ("between", 2), ("after", 2)):
        class Probe(Fields):
            scenario, copies = schedule, repeats

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(schedule == "after" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(schedule != "after", "unexpected completion")
                r.finish_start(pixels)
                menus += 1
        print("PASS:", schedule, repeats, "16 starts, peak", r.queued_defaults+2,
              "depth before count", r.depths[r.count_position])
    v.require((menus, held) == (64, 16), "field coverage")
    print("PASS: 80 starts, 64 verified menus and 16 pending 0x80")
    print("LIMIT: direct decoder entry, synthetic timing and contents, eleven selected fields.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
