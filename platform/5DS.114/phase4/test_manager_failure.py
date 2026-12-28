# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Continue the V31 constructor controls into Canon's first manager post."""
from itertools import product
from pathlib import Path
import sys

from test_startup_factory import (Constructed, GateReached, LOG, MACHINE, Ordered, PM, PM_TASK,
                                  SEQ, STATE, TABLE, bundle, expected_pixels, neutral, snapshot,
                                  stock, v)
from test_v13 import STAGE
import verify_v31

ASSERT, HEADER = 0xfe54d084, 0x512c
FAULTS = ("manager", "task", "buffer")
FLAGS = (False, True)


class Boundary(Exception):
    pass


class Beyond(Constructed):
    clear = False
    outcome = None

    def signal(self, mask):
        if mask == 0x110:
            # Check the 5DS.114 cold-start image, independently of the
            # simulator's zero-filled pages. Ordered seeded 0x511c only.
            src, lo, hi = (self.load(0xfe0a0120+i) for i in (0, 4, 8))
            v.require((src, lo, hi) == (0xfeeaa720, 0x4000, 0x1a770) and
                      self.cpu.mem_read(src+0x5118-lo, 32) == bytes(32) and
                      not self.load(HEADER) and not self.load(HEADER+4),
                      "unexpected cold manager completion words")
        try:
            super().signal(mask)
        except GateReached:
            v.require(mask == 0x110 and self.failure in FAULTS and self.posts == [0],
                      "wrong constructor boundary")
            if self.clear:
                # The release service is external. Vary only the residual
                # task word, without inventing a replacement manager.
                self.store(PM+4, 0)
        if mask == 0x110:
            pair = self.load(HEADER), self.load(HEADER+4)
            v.require(pair == ((0, 0) if self.failure else (0xfe0f15bd, 8)),
                      "wrong constructor completion words")
            v.require(self.load(0x5128) == 1, "missing common setup")

    def assertion(self, *args):
        self.outcome = args[2]
        raise Boundary

    def initial_steps(self, *, accepted=False):
        self.code.extend([(0xfe0efe0c, 0xfe0f005c), (0xfe0f0364, 0xfe0f039a),
                          (0xfe46658a, 0xfe4665b4), (0xfe46605c, 0xfe4660d4)])

        def region(handle, size, base):
            self.store(size, 0x1000)
            self.store(base, 0x3000000)
            return 0

        def calls(*items):
            return [(pc, (), 0) for pc in items]

        bounds = (0xfe46cdf0, (None, None, None), region)
        prefix = [(LOG, (0x8b, 5), 0), *calls(0xfe54b63e, 0xfe4102cc, *[0xfe3f4270]*3), bounds,
                  *calls(0xfe3f4278, 0xfe4148f4, 0xfe54cb0c, 0xfe3f4278)]
        if self.failure == "manager":
            return [*prefix, (ASSERT, (None, None, 0x2da), self.assertion)]
        task = 0 if self.clear else 5 if self.failure == "task" else PM_TASK
        # The task never started or was released. Return a modeled failure at
        # the send service. The caller and both assertion paths are stock.
        prefix.append((STAGE, (task, self.manager_addr, 14, 0, 1), 5 if self.failure and not accepted else 0))
        if self.failure and not accepted:
            return [*prefix, (ASSERT, (None, None, 0x38), self.assertion)]
        packet = PM+0x800
        return [*prefix, (0xfe3f4510, (32,), packet), (0xfe3f4528, (packet+28, None, 4), self.copy),
                (STAGE, (task, self.manager_addr, 0, packet, 32), 0), (0xfe46c376, (), 0x148), bounds,
                *calls(0xfe3f4278, 0xfe0fe1cc, 0xfe54b65a, 0xfe0f85d0, 0xfe0f6964,
                       0xfe1ff626, 0xfe17f33a), (0xfe3f43f8, (), 0x14a),
                (0xfe3f4360, (), 0x14c), (0xfe46c376, (), 0x14e),
                *calls(0xfe0f69c0, 0xfe0f6d4c), bounds, (0xfe3f4278, (0x480a,), 0)]

    def advance(self, index, services):
        if index:
            return super().advance(index, services)
        try:
            Ordered.advance(self, 0, self.initial_steps())
        except Boundary:
            v.require(self.failure and not self.pending and self.load(SEQ+28) == 1 and
                      not self.load(0x4914) and not self.load(0x4934) and not self.load(0x4bb0)
                      and not self.load(self.s["lifecycle"]) and not self.load(self.s["machine"])
                      and not self.load(0x4908) and not self.load(0x4918),
                      "shutdown registration, GUI or request already active")
            if self.failure == "buffer":
                v.require(self.load(STATE) == MACHINE and self.load(MACHINE+16) == TABLE,
                          "unexpected machine change")
            raise
        v.require(not self.failure and self.load(SEQ+32) == 0x208, "wrong first stage return")


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    if not dest:
        for fault, ten, thumb in product(FAULTS, FLAGS, FLAGS):
            for zero in ((False,) if fault == "manager" else FLAGS):
                class Failed(Beyond):
                    ten_first, failure, clear = ten, fault, zero

                r = Failed.__new__(Failed)
                try:
                    r.__init__(data, packets, thumb, 0, True)
                except Boundary:
                    v.require(r.outcome == (0x2da if fault == "manager" else 0x38), "wrong assertion")
                    print("OBSERVED: stage zero", fault, ten, thumb, zero, hex(r.outcome))
                else:
                    raise AssertionError("no failure boundary")
    for ten, thumb, before in product(FLAGS, FLAGS, FLAGS):
        if dest and (thumb or not before):
            continue

        class Successful(Beyond):
            ten_first = ten
            seen = []

        r = Successful(data, packets, thumb, 0, True)
        if before:
            r.install()
        r.begin_test(pixels)
        r.exercise("queued", True, 0, 0)
        if dest:
            which = "prior" if profile is verify_v31 else "current"
            snapshot(r, pixels, dest, f"stage0-{which}-"+("first" if ten else "last"),
                     "v32" if profile is verify_v31 else profile.TAG)
        print("PASS: stage zero through owned callback", ten, thumb, before)
    print("LIMIT: no camera, scheduler or real task errors. Failed startups stop before GUI creation.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
