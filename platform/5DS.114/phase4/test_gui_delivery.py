# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. A stop may only complete the request that issued its record."""
from itertools import product
from pathlib import Path
import sys

from test_gui_order_control import (GUI, ORDERS, bundle, expected_pixels, neutral,
                                    pair, snapshot, stock, v)
import verify_v31

CASES = ORDERS + ("duplicate-current",)
RECORDS = 0x1c7f0


def tag(r, ptr):
    return r.load(r.s["stop_records"]+8+(ptr-RECORDS)//4)


def verify(r, owner, deliveries, waiting=False):
    old, new = r.first, r.event_ptr
    v.require((tag(r, old), tag(r, new)) == (1, 2), "wrong producer labels")
    r.store(GUI+12, len(deliveries))
    sent = False
    for address in deliveries:
        live = address == new and not sent
        (r.poll if waiting else r.dispatch_stop)(address, 2 if live else None)
        sent |= live
        v.require(set(r.messages) == ({2} if sent else set()) and
                  r.load(owner+32) == 0x8000 and not r.fifo, "incorrect delivery")
    if sent:
        r.reply(2, True)
    v.require(not r.load(GUI+12) and not r.messages and
              r.ids() == ((2, 0, 2, 0) if sent else (2, 2, 1, 0)) and
              r.load(owner+32) == (0 if sent else 0x8000) and
              list(r.fifo) == ([0] if sent else []), "incorrect completion")
    return "current" if sent else "waiting"


def schedule(r, order):
    old, new = r.first, r.event_ptr
    return {"fifo": [old, new], "lost-old": [new], "lost-new": [old],
            "reverse": [new, old], "duplicate": [old, old],
            "duplicate-current": [new, new]}[order]


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (True, False)
    for order, thumb, busy, flag, reuse in product(CASES, flags, flags, (0, 1), flags):
        if dest and (thumb or not busy or flag or not reuse):
            continue
        r, owner = pair(data, packets, pixels, thumb, busy, flag, reuse)
        result = verify(r, owner, schedule(r, order))
        if dest:
            snapshot(r, pixels, dest, "delivery-"+order, profile.TAG)
        print("PASS:", profile.TAG.upper(), order, result, thumb, busy, flag, reuse)
    print("LIMIT: omitting the current event leaves its request pending.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
