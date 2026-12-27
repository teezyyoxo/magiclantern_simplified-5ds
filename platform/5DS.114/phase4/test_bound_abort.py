# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Verify the armed normal owner tracker leaves Canon abort alone."""
from itertools import product
from pathlib import Path
import sys

from test_active_paint import Active
from test_ownership_control import (RegisteredLink, TOKEN, bundle, expected_pixels, neutral,
                                    snapshot, stock, v)
from test_power_bridge import Bridge
import verify_v29


class Abort(RegisteredLink):
    incoming = Bridge.incoming

    def prepare(self, rom, abort=False):
        super().prepare(rom, True)


def main(out, rom, dest=None, *, profile=verify_v29):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, lost in product((False, True), (True, False), (False, True)):
        if dest and (thumb or not busy):
            continue
        r = Abort(data, packets, thumb, 1, busy)
        r.is_abort = True
        r.start(pixels)
        v.require(r.load(TOKEN+4) == r.s["observe_power"] and
                  r.load(r.s["lifecycle"]) == TOKEN, "missing V29 binding")
        Active.consume(r, pixels, lost)
        v.require(r.cpu.mem_read(r.s["lifecycle"]+4, 16) == bytes(16) and
                  r.delivered == (0x1000014f, 0, 0x20800) and r.releases == 1,
                  "abort allocated a normal stop or changed its controller record")
        if dest:
            snapshot(r, pixels, dest, "bound-abort-"+("lost" if lost else "done"), profile.TAG)
        print("PASS: abort with V29 registration", thumb, busy, lost)
    print("LIMIT: abort input and interrupt timing are supplied. Loss still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
