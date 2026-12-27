# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Make the first value itself a shutdown, during or just after registration."""
from itertools import product
from pathlib import Path
import sys

from test_early_owner import (Initialized, MACHINE, TABLE, TOKEN, bundle, expected_pixels, neutral,
                              snapshot, stock, v, verify_v30)
from test_ownership import Owned
from test_power_inbox import DURING, FREE, Inbox, PM, STAGES, parked
import test_v10

POINTS = ("before", *DURING, "after")


class InitialValue(Initialized):
    def consume(self, kind, packet, steps):
        if kind != 3:
            return super().consume(kind, packet, steps)
        self.handler = kind
        v.require(packet == self.power_packet, "wrong startup packet")
        self.call(0x2339, (MACHINE, PM, 3, packet, 40), MACHINE, *steps, (FREE, (packet,), 0),
                  limit=6000)
        names = ["registration", "token"] + ["link"] * 6
        if self.when == "before":
            names.insert(3 + self.prop_index, "subscriber")
        v.require([item[0] for item in self.timeline] == names and self.load(MACHINE+16) == TABLE
                  and self.timeline[1][1:] == (0, self.s["observe_power"], TOKEN),
                  "wrong publication or registration order")

    def check_first(self):
        callbacks = [item for item in self.timeline if item[0] == "subscriber"]
        v.require(callbacks == [("subscriber", TOKEN, self.s["observe_power"], TOKEN)]
                  and self.routes == [(3 if self.when == "before" else 0, 0)],
                  "first request arrived without a tracked token")


class DuringPaint(InitialValue, Owned):
    callback = Inbox.callback

    def __init__(self, data, packets, thumb, busy, when):
        self.when = when
        super().__init__(data, packets, thumb, 0, busy)

    def call(self, name, args, expected, *steps, **options):
        if name == 0xfe0f2b4d and args == (0,):
            return Inbox.call(self, name, args, expected, *steps, **options)
        return super().call(name, args, expected, *steps, **options)


class BeforeDisplay(InitialValue, Inbox):
    pass


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, when in product((False, True), (True, False), POINTS):
        if dest and (thumb or not busy):
            continue
        r = DuringPaint(data, packets, thumb, busy, when)
        r.begin_test(pixels)
        r.check_first()
        r.dispatch_stop(r.event_ptr, 1)
        r.reply(1, True)
        v.require(r.ids() == (1, 0, 1, 0) and list(r.fifo) == [0] and r.releases == 1,
                  "missing or duplicate first callback")
        if dest:
            snapshot(r, pixels, dest, "publication-"+when, profile.TAG)
        print("PASS: first value during paint", when, thumb, busy)
    for thumb, hold, abort, when in product((False, True), STAGES, (False, True), POINTS):
        if dest and (thumb or hold != "frame" or when != "before"):
            continue
        r = parked(data, packets, pixels, thumb, hold, abort, 2, when, cls=BeforeDisplay)
        r.check_first()
        v.require(r.cpu.mem_read(r.s["lifecycle"]+4, 16) == bytes(16),
                  "direct response left a phantom GUI number")
        r.finish(window_open=False)
        r.check_file()
        case = "abort" if abort else "normal"
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "publication-direct-"+case, profile.TAG)
        print("PASS: first value before display", when, thumb, hold, case)
    print("LIMIT: synthetic first value, serialized manager, external execute and media completion.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
