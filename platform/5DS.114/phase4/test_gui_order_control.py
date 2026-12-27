# SPDX-License-Identifier: GPL-2.0-or-later
"""V31 comparison. Vary delivery of two real stop records after V30 registration."""
from itertools import product
from pathlib import Path
import sys

from test_ownership import EXECUTE, GUI, REQUEST, bundle, expected_pixels, neutral, snapshot, stock, v
from test_restored_dispatch import Routed
import verify_v30

ORDERS = ("fifo", "lost-old", "lost-new", "reverse", "duplicate")


def pair(data, packets, pixels, thumb, busy, flag, reuse, cls=Routed):
    r = cls(data, packets, thumb, flag, busy)
    r.dispatched = []
    r.begin_test(pixels)
    r.begin_cancel(flag, False)
    owner = REQUEST if reuse else EXECUTE
    r.reissue_normal(owner, flag, flag)
    v.require(r.ids() == (2, 2, 0, 0) and r.load(GUI+12) == 2 and
              r.cpu.mem_read(r.first, 16) == r.cpu.mem_read(r.event_ptr, 16)
              and r.first != r.event_ptr and r.load(owner+32) == 0x8000,
              "missing pair of equal records in distinct slots")
    return r, owner


def original(r, owner, order):
    first, new = r.first, r.event_ptr
    if order.startswith("lost"):
        # Omit a delivery and match the simulated receive count to the survivor.
        r.store(GUI+12, 1)
    r.dispatch_stop(new if order in ("lost-old", "reverse") else first, None)
    v.require(not r.messages and r.load(owner+32) == 0x8000 and not r.fifo,
              "V30 first count advanced")
    if order.startswith("lost"):
        v.require(not r.load(GUI+12) and r.ids() == (2, 2, 1, 0), "wrong survivor state")
        return "waiting"
    # Duplicate substitutes the old pointer for the second receive.
    r.dispatch_stop(new if order == "fifo" else first, 2)
    r.reply(2, True)
    v.require(not r.load(owner+32) and list(r.fifo) == [0] and not r.load(GUI+12),
              "V30 second count failed to advance")
    return "current" if order == "fifo" else "stale"


def main(out, rom, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom, verify_v30)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (True, False)
    for order, thumb, busy, flag, reuse in product(ORDERS, flags, flags, (0, 1), flags):
        if dest and (thumb or not busy or flag or not reuse):
            continue
        r, owner = pair(data, packets, pixels, thumb, busy, flag, reuse)
        result = original(r, owner, order)
        if dest:
            snapshot(r, pixels, dest, "original-"+order, "v31")
        print("CONTROL: V30", order, result, thumb, busy, flag, reuse)
    print("LIMIT: the harness chooses which record the GUI receives. No physical loss inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
