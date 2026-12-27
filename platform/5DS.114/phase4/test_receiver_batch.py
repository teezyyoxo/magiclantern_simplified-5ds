# SPDX-License-Identifier: GPL-2.0-or-later
"""V26. Interleave queued receives with the real cancellation completion post."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from test_cancel_controller import EXECUTE, H, PIXELS, W
from test_receiver import (GUI, HALF, PM, SCHEDULES, SHUTDOWN, STARTS, Receiver, bundle,
                           expected_pixels, neutral, snapshot, stock, v, verify_v26)

TIMINGS = ("together", "active", "behind-ack", "after-ack")


class Batch(Receiver):
    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.task = deque()
        self.counts = []
        self.depths = []

    def offer(self, value):
        super().offer(value)
        self.task.append((10, value))
        self.depths.append(self.load(PM+24))

    def property_done(self):
        addr, args, posted = super().property_done()

        def enqueue(*values):
            result = posted(*values)
            self.task.append((5, SHUTDOWN))
            return result

        return addr, args, enqueue

    def receive(self, value, steps, busy):
        if not self.posts:
            self.offer(value)
            if self.timing == "together":
                self.offer(4)
                self.offer(0)
        v.require(self.task and self.task.popleft() == (10, value), "property receive reordered")
        super().receive(value, steps, busy)
        self.counts.append(self.load(self.record+12))

    def overlap(self, value, steps):
        v.require(self.load(PM+28) == SHUTDOWN and self.queued, "missing queued overlap")
        self.receive(value, steps, True)

    def cancel_completion(self):
        v.require(self.task and self.task.popleft() == (5, SHUTDOWN), "completion reordered")
        super().cancel_completion()
        self.counts.append(self.load(self.record+12))

    def batch(self, pixels, delivered):
        self.first = self.event_ptr
        if delivered:
            self.deliver_first()
        if self.timing != "together":
            self.offer(4)
            if self.timing == "active":
                self.offer(0)
        self.cancel_input()
        if self.timing in ("together", "active"):
            self.next_request(True)
            self.cancel_completion()
            counts = [1, 2, 3, 2]
            depths = [1, 2, 3] if self.timing == "together" else [1, 1, 2]
        else:
            if self.timing == "behind-ack":
                self.offer(0)
            self.cancel_completion()
            if self.timing == "after-ack":
                self.offer(0)
            self.next_request(True)
            counts, depths = [1, 2, 1, 2], [1, 1, 1]
        v.require(self.counts == counts and self.depths == depths and not self.acks and
                  not self.queued and not self.task and not self.fifo, "unfinished or reordered task")
        if not delivered:
            self.deliver_first()
        self.complete_first(EXECUTE)
        self.outstanding(2)
        v.require(self.load(GUI+12) == 1 and self.releases == 1 and not self.sent and
                  not self.writes and not self.handoffs and self.ring() == self.frozen and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "unexpected GUI or transport change")


def main(out, rom, dest=None, *, profile=verify_v26):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, delivered, start, timing, busy in product(
            (False, True), (False, True), STARTS, TIMINGS, (False, True)):
        if dest and (thumb or delivered or not busy or start != STARTS[-1]):
            continue
        r = Batch(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial = start
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
        r.timing = timing
        r.start(pixels)
        r.batch(pixels, delivered)
        if dest:
            snapshot(r, pixels, dest, "batch-"+timing, profile.TAG)
        print("OBSERVED: batch", timing, "thumb" if thumb else "arm", delivered, start, busy,
              "receive depths", r.depths, "subscriber counts", r.counts)
    print("LIMIT: FIFO scheduling and message arrivals are fixture choices. No physical power test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
