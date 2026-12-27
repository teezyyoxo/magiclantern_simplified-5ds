# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Check refusal to claim unrelated registrations and changed manager state."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_early_owner import (Factory, Initialized, MACHINE, PM, STAGE, TABLE, TOKEN, bundle,
                              expected_pixels, neutral, snapshot, stock, v, verify_v30)
from test_power_inbox import ALLOC, FREE, Inbox, RECORDS
from test_v10 import LOG
from test_v18 import SCHEDULES

SHAPES = {"cookie": (0, 0), "parent": (8, PM), "dispatch": (12, 0),
          "limit": (20, 26), "states": (24, 2), "state": (28, 1)}
CASES = ("valid", "allocation", "size", "argument", "raced", "pending",
         *SHAPES, *(f"key{i}" for i in range(6)))


class Limits(Initialized, Inbox):
    hold = None
    when = "after"
    slots = 0
    skip = False

    def __init__(self, case, *args):
        self.case_name = case
        super().__init__(*args)

    def construct(self):
        super().construct()
        if self.case_name in SHAPES:
            offset, value = SHAPES[self.case_name]
            self.original = self.load(MACHINE+offset)
            self.store(MACHINE+offset, value)

    def advance(self, index, services):
        if self.case_name not in SHAPES:
            return super().advance(index, services)
        Factory.advance(self, index, services)
        if index == 1:
            offset, value = SHAPES[self.case_name]
            v.require(self.load(STAGE) == self.stock_stage and self.load(MACHINE+16) == TABLE
                      and self.load(MACHINE+offset) == value and not self.load(self.s["machine"]),
                      "unexpected claim on changed manager")
            self.store(MACHINE+offset, self.original)

    def take_back(self, cpu, pc, size, unused):
        # The dispatcher already obtained the function. The manager has
        # independently returned to its ordinary table before function entry.
        self.store(MACHINE+16, TABLE)
        self.raced = True

    def process(self, rom):
        self.setup_power(rom, False)
        self.raced = False
        packet, case = self.power_packet, self.case_name
        if case.startswith("key"):
            pos = packet + 16 + 4*int(case[-1])
            self.store(pos, self.load(pos) ^ 0x10)
        if case == "argument":
            self.store(packet+4, 1)
        if case == "pending":
            self.store(0x4918, 1)
        if case == "raced":
            pc = self.s["register_power"]
            self.cpu.hook_add(UC_HOOK_CODE, self.take_back, begin=pc, end=pc)
        length = 44 if case == "size" else 40
        if case == "allocation":
            calls = [(ALLOC, (84,), 0), (LOG, (0, 6, None, 0xa68), 0)]
        else:
            calls = [(ALLOC, (84,), TOKEN)]
            calls.extend((ALLOC, (36,), RECORDS+64*i) for i in range(6))
            calls.append((FREE, (packet,), 0))
        self.call(0x2339, (MACHINE, PM, 3, packet, length), 0 if case == "allocation" else MACHINE,
                  *calls, limit=6000)
        expected = self.s["actions"] if case.startswith("key") or case in ("size", "argument") else TABLE
        v.require(self.load(MACHINE+16) == expected and self.raced == (case == "raced")
                  and self.load(self.s["lifecycle"]) == (TOKEN if case == "valid" else 0)
                  and self.load(0x4918) == int(case == "pending"), "unexpected owner or table")
        if case == "allocation":
            v.require(not self.load(0x4914), "allocation failure published a token")
        else:
            handler = self.s["observe_power"] if case == "valid" else 0xfe0f2c7b
            v.require(self.load(0x4914) == TOKEN and self.load(TOKEN+4) == handler
                      and self.load(TOKEN+8) == int(case == "argument"), "subscriber changed")


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for case, thumb in product(CASES, (False, True)):
        if dest and (thumb or case not in ("valid", "allocation", "raced", "limit")):
            continue
        r = Limits(case, data, packets, thumb, *SCHEDULES[0])
        r.start(pixels)
        r.process(data[0])
        if dest:
            snapshot(r, pixels, dest, "admission-"+case, profile.TAG)
        print("PASS: registration admission", case, thumb)
    print("LIMIT: checks table and subscriber ownership, no shutdown after a refused registration.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
