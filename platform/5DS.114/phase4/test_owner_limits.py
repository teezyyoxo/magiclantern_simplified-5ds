# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Check cancellation, handler availability and bounded callback storage."""
from itertools import product
from pathlib import Path
import sys

from test_ownership import (Owned, RECV, REQUEST, TOKEN, bundle, expected_pixels, neutral, snapshot,
                            stock, v, verify_v29)
from test_paint_pause import PaintPause
from test_v12 import LOCK, RW

CASES = ("late", "incomplete", "cancel", "duplicate", "missing", "full", "overflow")


class Late(Owned):
    register_early = False
    on_pause = PaintPause.on_pause

    def open_window(self, pixels, drop):
        self.watch_release()
        return PaintPause.open_window(self, pixels, drop)

    def ordinary(self):
        receive, steps = self.event(0, 8)
        self.drive(None, RECV, [receive, *LOCK, *steps, *LOCK])

    def start(self, pixels):
        super().start(pixels)
        v.require(not self.load(self.s["lifecycle"]) and not self.load(0x4914),
                  "bound before registration")
        self.install()
        self.protect_ring(RW)
        if self.incomplete:
            # Delay the last back-reference across one ordinary dispatch.
            self.store(TOKEN+80, 0)
            self.ordinary()
            v.require(not self.load(self.s["lifecycle"]) and self.load(TOKEN+4) == 0xfe0f2c7b,
                      "partial subscriber was changed")
            self.store(TOKEN+80, TOKEN)
        self.ordinary()
        self.enqueue_stop()
        self.check_event()


def limit(r, case):
    if case in ("late", "incomplete"):
        r.exercise("reverse", True, 0, 0)
        return
    r.dispatch_stop(r.event_ptr, 1)
    r.begin_cancel(0, False)
    if case == "cancel":
        r.reply(1, False)
        v.require(not r.load(0x4908) and not r.fifo and not r.messages, "canceled post")
        return
    if case == "overflow":
        # Model the last possible assignment without running four billion GUI events.
        for offset in (4, 12):
            r.store(r.base+offset, 0xffffffff)
        r.reissue_normal(REQUEST, 0, 0)
        r.dispatch_stop(r.event_ptr, None)
        r.reply(1, False)
        v.require(r.ids() == (0xffffffff, 0, 0xffffffff, 1) and not r.fifo,
                  "generation reused after exhaustion")
        return
    if case == "duplicate":
        r.reply(1, False)
        r.reissue_normal(REQUEST, 0, 0)
        r.dispatch_stop(r.event_ptr, 2)
        r.call(r.s["stop_reply"], (1, 0, 0), 0)
        v.require(not r.fifo and r.load(REQUEST+32) == 0x8000, "old number accepted twice")
        r.reply(2, True)
        r.call(r.s["stop_reply"], (2, 0, 0), 0)
        v.require(list(r.fifo) == [0], "duplicate completion")
        return
    last = 33 if case == "full" else 32
    for n in range(2, last+1):
        r.reissue_normal(REQUEST, 0, 0)
        r.dispatch_stop(r.event_ptr, n if n <= 32 else None)
        if n < last:
            r.begin_cancel(0, False)
    v.require(len(r.messages) == len({m[2] for m in r.messages.values()}) == 32 and
              all(r.load(m[2]+4) == k for k, m in r.messages.items()), "aliased live records")
    if last == 32:
        r.reply(32, True)
        v.require(r.ids() == (32, 0, 32, 0) and list(r.fifo) == [0], "last available slot")
    else:
        v.require(r.ids() == (33, 33, 33, 1) and r.load(REQUEST+32) == 0x8000 and
                  not r.fifo, "unexpected post with a full pool")
    for number in reversed(list(r.messages)):
        r.reply(number, False)
    v.require(list(r.fifo) == ([0] if last == 32 else []), "delayed callback changed the queue")


def main(out, rom, dest=None, *, profile=verify_v29):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for case, thumb, busy in product(CASES, (False, True), (True, False)):
        if dest and (thumb or not busy):
            continue
        fixture = Late if case in ("late", "incomplete") else Owned
        r = fixture(data, packets, thumb, 0, busy)
        r.incomplete = case == "incomplete"
        r.begin_test(pixels)
        limit(r, case)
        v.require(r.releases == 1 and not r.handoffs and not r.writes and r.ring() == r.frozen,
                  "unexpected transfer or window lifetime")
        if dest:
            snapshot(r, pixels, dest, "limit-"+case, profile.TAG)
        print("PASS: owner limit", case, thumb, busy, "stages", len(r.fifo))
    print("LIMIT: exhaustion leaves shutdown waiting. Late binding needs an idle dispatch.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
