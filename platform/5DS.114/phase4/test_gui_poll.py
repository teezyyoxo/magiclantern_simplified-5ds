# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. Supply missing, repeated and reordered events inside the display wait."""
from itertools import product
from pathlib import Path
import sys

from test_gui_delivery import (CASES, bundle, expected_pixels, neutral, pair, schedule,
                               snapshot, stock, v, verify)
from test_owned_wait import Waiting
import verify_v31


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for order, thumb, flag, reuse in product(CASES, flags, (0, 1), flags):
        if dest and (thumb or flag or not reuse):
            continue
        r, owner = pair(data, packets, pixels, thumb, True, flag, reuse, Waiting)
        result = verify(r, owner, schedule(r, order), waiting=True)
        v.require(not r.writes and not r.releases and not r.handoffs and
                  r.ring() == r.frozen, "display wait ownership changed")
        if dest:
            snapshot(r, pixels, dest, "poll-"+order, profile.TAG)
        print("PASS: wait", order, result, thumb, flag, reuse)
    print("LIMIT: the replay ends inside the display wait.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
