# SPDX-License-Identifier: GPL-2.0-or-later
"""V24 follow-up. Observe cancellation of a queued request during first paint."""
from itertools import product
from pathlib import Path
import sys

from test_active_paint import (Active, FREE, GUI, H, HALF, PIXELS, POINTS, QUEUE, RECV, ROOT,
                               SCHEDULES, W, WIN, bundle, expected_pixels, neutral,
                               profile, snapshot, stock, v)
from test_start_cancel import IDLE, REQUESTED, power_state
from test_v13 import BEGIN, INFO, LOG


class CancelPaint(Active):
    def cancel_request(self, queued=1):
        v.require(power_state(self) == REQUESTED and not self.load(self.s["watch"]),
                  "expected a queued request outside the display wait")
        # Use the same normal cancellation handler as the late-reply controls.
        self.call(0xfe0f2b4d, (4,), None, BEGIN, INFO, (0xfe52a552, (0x8c,), 0),
                  (LOG, (0, 5), 0), (0xfe3f3f5a, (self.q, 0), 0), (0xfe5eccce, (), 0),
                  (0xfe5dfbc0, (0, 0), 0), INFO)
        v.require(power_state(self) == IDLE and self.load(GUI+12) == queued and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  not self.fifo and not self.writes, "unexpected cancel or event state")

    def on_pause(self):
        super().on_pause()
        if self.during:
            self.cancel_request()

    def observe_delivery(self, pixels):
        if not self.during:
            self.cancel_request()

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        # Stop at the controller notification. Never synthesize a reply for
        # a canceled request or assume the real controller will accept it.
        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive),
                                               (FREE, (WIN,), 0), *self.ctrl_service()]))
        v.require(self.delivered == (0x1000014e, 0, 0x1c314) and power_state(self) == IDLE and
                  not self.load(GUI+12) and not self.load(WIN) and not self.load(ROOT+40) and
                  self.releases == 1 and not self.writes and not self.handoffs and
                  self.ring() == self.frozen and self.cpu.mem_read(PIXELS, 4*W*H) == pixels,
                  "unexpected window, transfer or delivery after cancellation")
        if self.capture:
            snapshot(self, pixels, self.capture, "cancel-paint-delivered", self.tag)


def main(out, rom, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, count, busy, during in product((False, True), POINTS, (False, True), (False, True)):
        if dest and (thumb or count != HALF or not busy or not during):
            continue
        r = CancelPaint(data, packets, thumb, *SCHEDULES[0])
        r.source, r.is_abort, r.count, r.busy, r.during = data[0], False, count, busy, during
        r.capture, r.name, r.tag = dest, "cancel-paint", profile.TAG
        r.start(pixels)
        r.observe_delivery(pixels)
        print("OBSERVED: canceled notification", "thumb" if thumb else "arm", count, busy, during)
    print("LIMIT: cancellation is scheduled explicitly. Later controller behavior remains unknown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
