# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Route each serial receive and acknowledgement through the restored dispatcher."""
from itertools import product
from pathlib import Path
import sys

from test_early_owner import (Early, MACHINE, ORDERS, PM, TABLE, TOKEN, bundle, expected_pixels,
                              neutral, snapshot, stock, v, verify_v30)
from test_power_inbox import HANDLERS, SHUTDOWN


class Routed(Early):
    def call(self, name, args, expected, *steps, **options):
        if self.published and name in (self.load(HANDLERS+80), self.load(HANDLERS+40)):
            # Use the lengths posted by the receiver and the arguments
            # supplied by the acknowledgement producer respectively.
            if name == self.load(HANDLERS+80):
                kind, arg = 10, 20
            else:
                kind, arg = 5, args[2]
                v.require(args[1:] == (TOKEN, SHUTDOWN), "wrong acknowledgement")
            v.require(args[0] == PM and self.load(MACHINE+16) == TABLE and
                      self.load(TOKEN+4) == self.s["observe_power"], "owner lost after registration")
            self.dispatched.append(kind)
            return super().call(0x2339, (MACHINE, PM, kind, args[1], arg), MACHINE, *steps, **options)
        return super().call(name, args, expected, *steps, **options)


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for order, before, thumb, flag, reuse in product(ORDERS, flags, flags, (0, 1), flags):
        if dest and (thumb or not flag or not reuse or order not in ("queued", "reverse")):
            continue
        r = Routed(data, packets, thumb, flag, True)
        r.dispatched = []
        if before:
            r.install()
            v.require(r.published and r.load(r.s["lifecycle"]) == TOKEN and
                      not r.load(0x7384), "subscriber missing before GUI startup")
        r.begin_test(pixels)
        r.exercise(order, reuse, flag, flag)
        expected = [10, 10, 5, 10] if flag else [10, 10, 10]
        v.require(r.dispatched == expected and r.load(MACHINE+16) == TABLE and
                  r.load(MACHINE+28) == 0, "unexpected property dispatch")
        point = "before" if before else "during"
        if dest:
            snapshot(r, pixels, dest, f"routed-{point}-{order}", profile.TAG)
        print("PASS: restored dispatcher", order, point, thumb, flag, reuse)
    print("LIMIT: the replay schedules the state-machine calls after the actual queue posts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
