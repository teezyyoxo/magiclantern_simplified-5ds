# SPDX-License-Identifier: GPL-2.0-or-later
"""V50. Resolve the remaining group-three defaults against FileMgr registration."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP

from test_services import REGS, STACK
from test_startup_traffic import START, Defaults
from test_startup_volume import (FM, LOG, FLAGS, INDEX, OWNER, RECORD, SEQ, Volume, Measured,
                                 bundle, expected_pixels, stock, v, verify_v33)

TABLE = 0xfe9fbf44
ROWS = {5: 0x8003000b, 6: 0x8003000c, 7: 0x8003000d, 11: 0x8003002d, 44: 0x80030028}
LAST = 0x80030015


class Owners(Volume):
    updates = ()
    count_position = 28
    shared_count = 1

    @property
    def queued_defaults(self):
        return 35+len(self.updates)

    def initial_messages(self):
        super().initial_messages()
        cpu = self.cpu
        saved = cpu.context_save()
        self.store(0xa348, INDEX+0x400)
        cpu.reg_write(UC_ARM_REG_SP, STACK-32)
        cpu.reg_write(UC_ARM_REG_R4, 0xa33c)
        cpu.reg_write(UC_ARM_REG_R6, TABLE)
        self.shared, self.seen = [], []
        self.copy(0xa1d0, 0xfeeb08f0, 8)
        v.require(self.load(0xa1d4) == 1, "initial delivery flag")
        self.code.extend([(0xfe46eb6e, 0xfe46eb72), (0xfe51675c, 0xfe516776), (0xfe2680fc, 0xfe268108)])
        with self.allow((0xfe2df2b8, 0xfe2df2da), (0xfe2df480, 0xfe2df4aa), (0xfe350a5a, 0xfe350b1c)):
            for i, key in ROWS.items():
                row = TABLE+16*i
                rec, owner = RECORD+36*i, OWNER+24*i
                v.require(self.load(row) == 3 and self.load(row+8) == key, "group-three row")
                self.pending = deque([(0xfe3f4510, (36,), rec), (0xfe3f4528, (rec+4, row+12, 4), self.copy),
                                      (0xfe3f4510, (24,), owner)])
                cpu.reg_write(UC_ARM_REG_R5, i)
                if i == 44:
                    # Isolate the direct registration. The preceding unrelated
                    # result occupies index 43 and is not used in this test.
                    cpu.reg_write(REGS[0], 0)
                    start, end = 0xfe2df481, 0xfe2df4aa
                else:
                    start, end = 0xfe2df2b9, 0xfe2df2d8
                cpu.emu_start(start, end, count=5000)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == end and not self.pending
                          and self.load(INDEX+0x400+4*i) == self.load(rec+24) == owner
                          and self.load(rec) == key and self.load(rec+8) == 4
                          and self.load(rec+4) == int(i < 8), "group-three registration")
                self.extra[key] = rec+4
        cpu.context_restore(saved)
        keys = [self.load(0xfe745478+4*i) for i in range(37)]
        v.require([k for k in keys if k >= 0x80000000 and k not in self.extra] == [LAST], "remaining owner")

    def register_subscriber(self):
        super().register_subscriber()
        if not self.early:
            return
        key = ROWS[44]
        pm = self.manager_addr
        v.require(len(self.nodes[key]) == 2 and self.load(pm+28) == 0xffffffff, "subscribers")
        # Enter the update and notification routines directly after the
        # last registration. The schedule and publisher values are supplied.
        self.native = True
        with self.allow(*START):
            for value in self.updates:
                self.store(INDEX+0x800, value)
                Defaults.call(self, 0xfe34d821, (pm, key, INDEX+0x800, 4), self.machine_addr)
                Defaults.call(self, 0xfe34d715, (pm, key, 0), self.machine_addr)
                v.require(self.load(self.extra[key]) == value, "publication")
        self.native = False

    def expected_batch(self):
        key = ROWS[44]
        return super().expected_batch()+[(FM, 1, key, self.extra[key])]*len(self.updates)

    def step(self, cpu, pc, size, data):
        if pc == 0xfe31cba4 and cpu.reg_read(REGS[1]) == ROWS[44]:
            ptr = cpu.reg_read(REGS[2])
            self.seen.append((ptr, self.load(ptr)))
        super().step(cpu, pc, size, data)

    def observe(self, cpu, pc, size, event):
        if event == "default" and cpu.reg_read(REGS[0]) == ROWS[5]:
            v.require(self.load(cpu.reg_read(REGS[2])) == 1, "shared power value")
            self.shared.append(ROWS[5])
            return
        super().observe(cpu, pc, size, event)

    def extra_steps(self, key, pos):
        if key in (ROWS[5], ROWS[6]):
            return [(LOG, (0x24, 2), 0)]
        return super().extra_steps(key, pos)

    def check_file(self):
        record = self.load(self.nodes[LAST][0][0]+4)-28
        v.require(self.shared == [ROWS[5]]*self.shared_count and self.load(record) == LAST
                  and not self.load(record+8) and not self.load(record+24),
                  "shared default or late owner")
        super().check_file()
        last = self.updates[-1] if self.updates else 0
        v.require(self.seen == [(self.extra[ROWS[44]], last)]*(1+len(self.updates))
                  and self.load(FM+0x204) == int(bool(last & 4)), "published values")
        v.require(self.load(0xe8cc) == self.load(0xe8d0) == 1
                  and not self.load(0xa1d4) and not any(self.load(FM+0xec+108*i) for i in range(3)),
                  "initial drive values")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for schedule, values in (("normal", ()), ("normal", (4,)), ("normal", (4, 0)),
                             ("normal", (4, 4)), ("between", (4, 0, 4)), ("after", (4, 0, 4))):
        class Probe(Owners):
            scenario, updates = schedule, values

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
                complete += 1
        print("PASS:", schedule, values, "16 starts, peak file depth", r.queued_defaults+2,
              "before count", r.depths[r.count_position])
    v.require((complete, held) == (80, 16), "owner coverage")
    print("PASS: 96 starts, 80 verified menus and 16 pending 0x80")
    print("LIMIT: selected owner rows, supplied defaults and publications, bounded non-file subscribers.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
