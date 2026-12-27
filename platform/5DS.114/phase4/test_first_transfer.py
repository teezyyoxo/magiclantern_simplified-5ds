# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Follow the registration-time owner into kernel delivery, media and abort."""
from itertools import product
from pathlib import Path
import sys

from test_active_paint import Active
from test_bound_abort import Abort
from test_early_owner import (Initialized, TOKEN, bundle, expected_pixels, neutral, snapshot,
                              stock, v, verify_v30)
from test_owned_post import Continued, ORDERS, OUTCOMES


class Transfer(Initialized, Continued):
    pass


class Interrupt(Initialized, Abort):
    pass


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, lost in product((False, True), (True, False), (False, True)):
        if dest and (thumb or not busy):
            continue
        r = Interrupt(data, packets, thumb, 1, busy)
        r.is_abort = True
        r.start(pixels)
        v.require(r.published and r.load(TOKEN+4) == r.s["observe_power"], "untracked abort")
        Active.consume(r, pixels, lost)
        v.require(r.cpu.mem_read(r.s["lifecycle"]+4, 16) == bytes(16) and
                  r.delivered == (0x1000014f, 0, 0x20800) and r.releases == 1 and
                  len(r.handoffs) == 1, "wrong abort routing or handoff")
        if dest:
            snapshot(r, pixels, dest, "early-abort-"+("lost" if lost else "done"), profile.TAG)
        print("PASS: early abort", thumb, busy, lost)
    flags = (True, False)
    for order, case, busy, waiting, thumb in product(ORDERS, OUTCOMES, flags, flags, flags):
        if dest and (thumb or not waiting or not busy or order != "reverse"):
            continue
        r = Transfer(data, packets, thumb, 0, busy)
        r.begin_test(pixels)
        r.continue_request(order, waiting)
        r.execute(case)
        submitted = case in ("execute", "lost")
        v.require(r.published and r.handoffs == ([0x0100180f] if submitted else []) and
                  len(r.writes) == 2*int(submitted) and not r.fifo and r.releases == 1 and
                  r.ring() == r.frozen and not r.load(r.base+8), "unexpected power state")
        if dest:
            snapshot(r, pixels, dest, "early-post-"+case, profile.TAG)
        print("PASS: early post", order, case, busy, waiting, thumb)
    print("LIMIT: task timing, media return and interrupt delivery are modeled. Loss still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
