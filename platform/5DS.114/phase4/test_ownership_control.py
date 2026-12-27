# SPDX-License-Identifier: GPL-2.0-or-later
"""Register the stock shutdown subscriber before the GUI processes its initial event."""
from pathlib import Path
from itertools import product
import sys

import verify_v28
from test_peer_link import Serial, SCHEDULES, HALF, GUI, bundle, expected_pixels, neutral, snapshot, stock, v
from test_power_registration import TOKEN
from test_v13 import EXECUTE, REQUEST


class RegisteredLink(Serial):
    defer_edge = False
    prepared = False
    register_early = True
    registered = False

    def __init__(self, data, packets, thumb, flag, busy):
        self.initial, self.rx_initial, self.start_slot, self.trailer = 78, 79, 49, flag
        self.source, self.count, self.slots, self.busy, self.is_abort = data[0], HALF, 2, busy, False
        super().__init__(data, packets, thumb, *SCHEDULES[0])
        self.prepare(self.source, False)
        if not self.register_early:
            v.require(not self.load(0x4914), "unexpected subscriber")
            return
        self.install()
        v.require(self.load(0x4914) == TOKEN and self.load(TOKEN+4) == 0xfe0f2c7b,
                  "missing original power registration")

    def native(self):
        # The display fixtures still own startup until the first paint.
        if self.prepared:
            super().native()

    def prepare(self, rom, abort=False):
        if self.prepared:
            self.native()
            self.prepare_refresh()
            return
        super().prepare(rom, abort)
        self.prepared = True

    def install(self):
        if not self.registered:
            super().install()
            self.registered = True


def main(out, rom, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom, verify_v28)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, flag, busy, delivered in product((False, True), (0, 1), (False, True), (False, True)):
        if dest and (thumb or flag or not busy):
            continue
        r = RegisteredLink(data, packets, thumb, flag, busy)
        r.start(pixels)
        r.compare(pixels, flag, flag, delivered)
        v.require(r.serial_frames == 3 and r.load(GUI+12) == 1 and list(r.fifo) == [0] and
                  not r.load(EXECUTE+32) and r.releases == 1, "V28 control did not advance early")
        point = "controller" if delivered else "gui"
        if dest:
            snapshot(r, pixels, dest, "control-"+point, "v29")
        print("CONTROL: V28 early advance", thumb, flag, busy, point)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
