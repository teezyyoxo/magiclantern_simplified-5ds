# SPDX-License-Identifier: GPL-2.0-or-later
"""Repeat the GUI overlap using Canon's power property callbacks."""
from itertools import product
from pathlib import Path
import sys

from test_abort_wake import Abort
from test_power_bridge import ABORT, Bridge, PM, SHUTDOWN
from test_shutdown_wake import (During, SCHEDULES, STAGES, WIN, bundle, expected_pixels,
                                neutral, profile, stock, v)


class Normal(Bridge, During):
    def update(self, value, steps):
        self.incoming(value, steps)

    def check_ack(self, deliver):
        v.require(deliver, "expected normal completion")
        self.acknowledge()


class Aborting(Bridge, Abort):
    """Use the same registered owner for the abort stage."""


def main(out, rom_path, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, abort in product((False, True), STAGES, (False, True)):
        points = ("direct", "missing") if abort else ("returned",)
        for point in ("worker", "inline", "silent", "lost", *points):
            if dest and (thumb or wait != "frame" or point != "worker"):
                continue
            cls = Aborting if abort else Normal
            route = "abort" if abort else "normal"
            r = cls(data, packets, thumb, *SCHEDULES[0])
            r.source, r.pause_at, r.capture, r.prefix = data[0], wait, dest, "peer-"+route
            r.slots, r.skip, r.when, r.point = (0 if point == "inline" else 2), False, "native", point
            r.start(pixels)
            r.settle(pixels)
            pending = point in ("silent", "missing")
            if abort and not pending:
                r.acknowledge()
            expected = [(10, ABORT, 0)] if abort else [(10, SHUTDOWN, 0), (10, SHUTDOWN, 3)]
            v.require(r.routes[2:] == expected and not r.acks and
                      r.load(PM+28) == (r.prop if pending else 0xffffffff) and
                      r.load(r.record+12) == int(pending) and
                      len(r.handoffs) == int(not pending) and
                      bool(r.load(WIN)) == (not abort or point in ("direct", "silent")),
                      "unexpected bridge, queue, transfer or window outcome")
            print("PASS: bridge wake", route, point, "thumb" if thumb else "arm", wait,
                  "transfers", len(r.handoffs), "open", bool(r.load(WIN)))
    print("LIMIT: peer responses are model inputs. The timer and real media remain outside this test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
