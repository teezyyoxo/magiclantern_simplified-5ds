# SPDX-License-Identifier: GPL-2.0-or-later
"""V24. Interrupt ordinary dismissal before, during or after restoring the underlay."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_NONE

import test_v10
from test_active_paint import (Active, FINISHED, FREE, GUI, H, MANAGER, PIXELS, RECV,
                                ROOT, SCHEDULES, W, WIN, bundle, expected_pixels, neutral,
                                profile, snapshot, stock, v)
from test_paint_pause import Paused, Startup, offset
from test_v12 import LOCK
from test_v10 import RW

STOPS = ("before", "restore", "unlink", "free")


class Retiring(Active):
    def open_window(self, pixels, drop):
        return Startup.open_window(self, pixels, drop)

    def stop_at_entry(self, cpu, pc, size, data):
        raise Paused

    def on_pause(self):
        v.require(not self.load(GUI+12) and self.load(self.panel+4) == 1,
                  "ordinary key not consumed before interrupt")
        if self.point != "before":
            v.require(self.load(self.panel) == FINISHED, "retirement not started")
        if self.point == "free":
            # Count the resumed entry, not the pause before its first instruction.
            self.watch_release()
        self.enqueue_stop()
        # The ordinary key handler may temporarily borrow the wait slot.
        self.protect_ring(RW)

    def dismiss(self, pixels, key, changed):
        if self.point != "free":
            self.watch_release()
        receive, canon = self.event(0, key)
        self.protect_ring(RW)
        old = bytearray(test_v10.BACKGROUND)
        menu = bytearray(pixels)
        if changed:
            # A newer stock pixel must survive any attempted restoration.
            n = offset(29)
            old[n:n+4] = menu[n:n+4] = bytes.fromhex("3173baff")
            self.cpu.mem_write(PIXELS+n, bytes(menu[n:n+4]))
        if self.point == "restore":
            self.arm_store(menu, old)
        else:
            pc = {"before": self.s["v10_event"], "unlink": 0xfe488bf4,
                  "free": 0xfe45ea4c}[self.point]
            self.hook = self.cpu.hook_add(UC_HOOK_CODE, self.stop_at_entry, begin=pc, end=pc)
        lock = [] if self.busy else LOCK
        self.drive(None, RECV, self.allocator([receive, (FREE, (WIN,), 0), *lock, *canon, *lock]))
        self.check_event()
        expected = menu if self.point == "before" else old
        v.require(self.releases == 1 and not self.load(self.panel+8) and
                  self.load(MANAGER+12) == ROOT and not self.load(ROOT+40) and
                  self.cpu.mem_read(PIXELS, 4*W*H) == expected,
                  "partial restore, newer pixel overwritten or missing free")
        self.protect_ring(UC_PROT_NONE)
        self.consume(expected, False)


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, abort, point, busy, key, changed in product(
            (False, True), (False, True), STOPS, (False, True), (6, 11, 0x50), (False, True)):
        if dest and (thumb or not abort or point not in ("before", "restore") or
                     busy or key != 6 or changed):
            continue
        r = Retiring(data, packets, thumb, *SCHEDULES[0])
        r.source, r.is_abort, r.busy = data[0], abort, busy
        r.capture, r.tag, r.point, r.name = dest, profile.TAG, point, "dismiss-"+point
        r.start(pixels)
        if dest and point == "restore":
            snapshot(r, pixels, dest, "dismiss-start", profile.TAG)
        r.dismiss(pixels, key, changed)
        print("PASS: retirement", "abort" if abort else "normal", "thumb" if thumb else "arm",
              point, "busy", busy, "key", key, "newer pixel", changed)
    print("LIMIT: a busy ring is a modeled index change. Real scanout and interleaving are unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
