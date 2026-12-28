# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. Vary construction relative to stage one, and delivery relative to GUI startup."""
from itertools import permutations, product
from pathlib import Path
import sys

from test_early_owner import (Early, Factory, MACHINE, STAGE, TABLE, TOKEN, bundle, expected_pixels,
                              neutral, snapshot, stock, v)
from test_ownership import EXECUTE, GUI
from test_startup_services import Ordered, SEQ
import verify_v31

POINTS = ("stage0", "stage1", "late")


class Timing(Early):
    machine_addr = MACHINE

    def advance(self, index, services):
        if (index, self.point) in ((0, "stage0"), (1, "stage1")):
            self.construct()
        Ordered.advance(self, index, services)
        if index == 1:
            v.require(self.load(STAGE) == self.stock_stage and
                      self.load(SEQ+32) == 0x102080 and not self.load(0x4914) and
                      not self.load(GUI+0x30), "stage one crossed the GUI barrier")
            if self.point == "late":
                self.construct()
            table = TABLE if self.point == "late" else self.s["actions"]
            v.require(self.load(self.machine_addr+16) == table, "unexpected stage-one action table")

    def signal(self, mask):
        super().signal(mask)
        if mask in Ordered.order:
            self.seen.append(mask)
            remaining = 0x102080 ^ sum(self.seen)
            v.require(self.load(SEQ+32) == remaining and not self.load(GUI+0x30)
                      and self.posts == ([] if remaining else [2]), "early GUI or stage advance")

    def consume(self, kind, packet, steps):
        Factory.consume(self, kind, packet, steps)
        if kind == 3:
            fn, owner = (0xfe0f2c7b, 0) if self.point == "late" else (self.s["observe_power"], TOKEN)
            v.require(self.timeline[1:4] == [("token", 0, fn, owner), ("link", TOKEN, fn, owner),
                                            ("subscriber", TOKEN, fn, owner)],
                      "wrong token, first link or subscriber order")


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for at, timing, before, thumb in product(POINTS, permutations(Ordered.order), flags, flags):
        if dest and (thumb or timing != Ordered.order):
            continue

        class Schedule(Timing):
            point, order = at, timing
            seen = []

        r = Schedule(data, packets, thumb, 0, True)
        if before:
            r.install()
        if at == "late" and not before:
            r.start(pixels)
            v.require(not r.load(r.s["lifecycle"]), "unexpected late binding")
            r.compare(pixels, 0, 0, False)
            v.require(r.load(GUI+12) == 1 and list(r.fifo) == [0] and not r.load(EXECUTE+32),
                      "missed the unowned control")
            result = "CONTROL: stale advance"
        else:
            r.begin_test(pixels)
            r.exercise("queued", True, 0, 0)
            result = "PASS: fallback" if at == "late" else "PASS: registration"
        v.require(r.published and tuple(r.seen) == timing, "missing startup boundary")
        when = "before" if before else "during"
        if dest:
            snapshot(r, pixels, dest, f"ordering-{at}-{when}", profile.TAG)
        print(result, at, when, timing, thumb)
    print("LIMIT: manager construction is scheduled independently of the supplied service handle.")
    print("LIMIT: the late control does not establish that this order occurs on the camera.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
