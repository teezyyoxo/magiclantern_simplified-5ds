# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Carry the initialized startup table from pre-init into the actual sequencer."""
from itertools import product
from pathlib import Path
import sys

from test_ownership import ORDERS, Owned
from test_registration_order import (Factory, MACHINE, PM, STAGE, TABLE, TOKEN, bundle, expected_pixels,
                                     neutral, snapshot, stock, v)
import verify_v30


class Initialized(Factory):
    # Use a modeled Canon heap slot outside the ML application.
    power_packet = PM + 0xc00
    register_early = False
    copied = False
    stock_stage = 0xfe0f08dd

    def call(self, name, args, expected, *steps, **options):
        if name != self.s["my_init_task"]:
            return super().call(name, args, expected, *steps, **options)
        # Other startup fixtures fill this area just before the sequencer.
        # Use the stock RAM initializer here, before either pre-init call.
        if not self.copied:
            self.copy(0x451c, 0xfeeaac3c, 0xc0)
            self.copied = True
        prior = self.load(0x46ec)
        result = super().call(name, args, expected, *steps, **options)
        target = self.stock_stage if prior else self.s["stage_one"]
        v.require(self.load(STAGE) == target, "unexpected stage ownership at pre-init")
        return result

    def copy(self, dst, src, size):
        if self.copied and (dst, src, size) == (0x451c, 0xfeeaac3c, 0xc0):
            v.require(self.load(STAGE) == self.s["stage_one"], "lost startup before sequencer")
            return dst
        return super().copy(dst, src, size)

    def advance(self, index, services):
        super().advance(index, services)
        if index == 1:
            expected = bytearray(self.cpu.mem_read(TABLE, 224))
            expected[28:32] = self.s["register_power"].to_bytes(4, "little")
            v.require(self.load(STAGE) == self.stock_stage and self.load(MACHINE+16) == self.s["actions"]
                      and self.cpu.mem_read(self.s["actions"], 224) == expected,
                      "stage not restored or unrelated property handler changed")

    def consume(self, kind, packet, steps):
        super().consume(kind, packet, steps)
        if kind == 3:
            wrapped = self.s["observe_power"]
            v.require(self.timeline[1] == ("token", 0, wrapped, TOKEN) and
                      self.timeline[2] == ("link", TOKEN, wrapped, TOKEN) and
                      self.timeline[3] == ("subscriber", TOKEN, wrapped, TOKEN),
                      "ownership missing during publication or first default")


class Early(Initialized, Owned):
    pass


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for order, reuse, thumb, busy, first, cancel, new in product(
            ORDERS, (True, False), (False, True), (True, False), (0, 1), (0, 1), (0, 1)):
        if dest and (thumb or not busy or first or not cancel or new):
            continue
        r = Early(data, packets, thumb, first, busy)
        v.require(not r.load(0x4914), "unexpected subscriber before GUI dispatch")
        r.begin_test(pixels)
        v.require(r.published and not r.releases, "missing registration during first paint")
        r.exercise(order, reuse, cancel, new)
        label = order + ("-reuse" if reuse else "-fresh")
        if dest:
            snapshot(r, pixels, dest, "early-owner-"+label, profile.TAG)
        print("PASS: early registration", label, thumb, busy, first, cancel, new)
    print("LIMIT: service replies, task scheduling and sender timing are modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
