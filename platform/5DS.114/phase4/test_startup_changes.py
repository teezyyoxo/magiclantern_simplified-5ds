# SPDX-License-Identifier: GPL-2.0-or-later
"""V51. Compare changed kind-13 fields before subscription and during FileMgr drain."""
from itertools import product
from pathlib import Path
import sys

from test_services import REGS
from test_startup_fields import (FLAGS, FM, ROWS, SEQ, TARGETS, Fields, bundle, expected_pixels,
                                 stock, v, verify_v33)
from test_startup_tasks import FM_ENTRY, FQUEUE, PM_ENTRY
from test_startup_volume import Volume
from test_startup_owners import Owners

DRIVES = (ROWS[5], ROWS[6], ROWS[7])
ONES, ZEROS = (1, 1, 1), (0, 0, 0)


# In order, the observed words per drive, final skip flags and the two
# lower service values. A set flag can suppress a later nonzero update.
CASES = {
    "lead": (["0"]*3, ONES, (0, 0)),
    "zero": (["00"]*3, ONES, (0, 0)),
    "restore": (["111"]*3, ZEROS, (1, 1)),
    "split": (["011", "111", "111"], (1, 0, 0), (0, 1)),
    "drain": (["011"]*3, ONES, (0, 0)),
    "change": (["10"]*3, ONES, (0, 0)),
}


class Changes(Fields):
    def initial_messages(self):
        self.copies = {"zero": 1, "restore": 2, "split": 1, "drain": 1}.get(self.scenario, 0)
        self.posts_during_drain = len(TARGETS) if self.scenario in ("split", "drain", "change") else 0
        self.reads = [[], [], []]
        self.sent_change = False
        super().initial_messages()

    def register_subscriber(self):
        # Skip Fields' constant copies. Only the initial decode at the
        # beginning of stage zero is shared with that test.
        Owners.register_subscriber(self)
        if self.early and self.copies:
            self.drive_values = ZEROS
            self.decode(1)
            if self.copies == 2:
                self.drive_values = ONES
                self.decode(1)

    def call(self, name, args, expected, *calls, **opts):
        if name == PM_ENTRY and self.early and len(self.entries) == 5 and self.scenario == "lead":
            # Between the first two manager registrations, before FileMgr
            # subscribes. One manager dispatch finishes before the next.
            self.drive_values = ZEROS
            self.decode(1)
            v.require(not self.depths, "early file delivery")
        super().call(name, args, expected, *calls, **opts)
        if name != FM_ENTRY or self.sent_change or not self.posts_during_drain:
            return
        trigger = DRIVES[0] if self.scenario == "split" else DRIVES[2]
        if args[1:3] != (1, trigger):
            return
        self.sent_change = True
        self.drive_values = ZEROS if self.scenario == "change" else ONES
        depth = self.load(FQUEUE+16) >> 16
        # Direct decoder entry between completed FileMgr dispatches.
        # The external notice time and the context change are supplied.
        self.decode(1)
        v.require(self.depths[-11:] == list(range(depth, depth+11)) and
                  list(self.file_queue)[-11:] == [(FM, 1, k, self.extra[k]) for k in TARGETS.values()],
                  "drain posts")

    def observe(self, cpu, pc, size, event):
        if event == "default" and cpu.reg_read(REGS[0]) == DRIVES[0]:
            v.require(self.load(cpu.reg_read(REGS[2])) == self.drive_values[0], "shared field")
            self.shared.append(DRIVES[0])
            return
        super().observe(cpu, pc, size, event)

    def step(self, cpu, pc, size, data):
        if pc == 0xfe31cba4 and cpu.reg_read(REGS[1]) in DRIVES:
            key = cpu.reg_read(REGS[1])
            ptr = cpu.reg_read(REGS[2])
            v.require(ptr == self.extra[key], "drive pointer")
            self.reads[DRIVES.index(key)].append(self.load(ptr))
        super().step(cpu, pc, size, data)

    def extra_steps(self, key, pos):
        return super().extra_steps(key, 2 if self.load(self.file+28) == 2 else pos)

    def check_file(self):
        Volume.check_file(self)
        flags = tuple(self.load(FM+0xec+108*i) for i in range(3))
        reads, expected, values = CASES[self.scenario]
        v.require(self.sent_change == bool(self.posts_during_drain) and
                  self.shared == [DRIVES[0]]*len(reads[0]), "publication count")
        v.require(self.reads == [list(map(int, row)) for row in reads], "drain observations")
        v.require(flags == expected and (self.load(0xe8cc), self.load(0xe8d0)) == values
                  and not self.load(0xa1d4) and self.load(SEQ+32) == 0x100000, "drive state")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    starts = 0
    for name, (reads, flags, values) in CASES.items():
        class Probe(Changes):
            scenario = name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            starts += 1
        print("PASS:", name, "16 starts, reads", reads, "flags", flags, "values", values)
    v.require(starts == 96, "changed fields coverage")
    print("PASS: 96 verified menus, count before prepare throughout")
    print("LIMIT: supplied field changes and interleavings, absent drives and bounded other subscribers.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
