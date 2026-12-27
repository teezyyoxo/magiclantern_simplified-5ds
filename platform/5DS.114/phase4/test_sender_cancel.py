# SPDX-License-Identifier: GPL-2.0-or-later
"""V27. Vary completion requests independently on request, cancel and replacement."""
from itertools import product
from pathlib import Path
import sys

from test_cancel_controller import BEGIN, EXECUTE, H, IDLE, INFO, PIXELS, W, power_state
from test_sender_defaults import (Defaults, GATE, GUI, HALF, PM, SCHEDULES, SHUTDOWN, bundle,
                                  expected_pixels, neutral, snapshot, stock, v, verify_v27)


class Mixed(Defaults):
    def input(self, value, calls, tracked):
        if tracked:
            self.overlap(value, calls)
        else:
            self.incoming(value, calls)

    def replace(self, tracked):
        self.prepare_refresh()
        # Use a different allocation so the earlier and newer owners can
        # be distinguished independently of their identical GUI records.
        self.input(0, [BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                       *self.create(EXECUTE), *self.producer()], tracked)
        v.require(self.first != self.event_ptr and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  self.cpu.mem_read(self.first, 16) == self.event_bytes and
                  power_state(self) == (EXECUTE, 0, 0, 1) and self.load(EXECUTE+32) == 0x8000,
                  "replacement not awaiting its GUI event")

    def begin_cancel(self, cancel, delivered):
        first = self.trailer
        self.first = self.event_ptr
        if delivered:
            self.deliver_first()

        self.trailer = cancel
        steps = self.cancel_steps()
        if first or cancel:
            steps.append(self.property_done())
        self.input(4, steps, first)
        v.require(power_state(self) == IDLE and not self.fifo and
                  self.load(self.record+12) == first+int(bool(first or cancel)),
                  "wrong cancellation state")
        if first:
            self.cancel_completion()
        elif cancel:
            self.local_ack()
        v.require(not self.acks and self.load(self.record+12) == first and
                  self.load(PM+28) == (SHUTDOWN if first else 0xffffffff),
                  "unfinished cancellation completion")

    def compare(self, pixels, cancel, new, delivered):
        first = self.trailer
        self.begin_cancel(cancel, delivered)
        replaced = new is not None
        if replaced:
            self.trailer = new
            self.replace(first)
        if not delivered:
            self.deliver_first()
        self.complete_first(EXECUTE if replaced else 0)
        ack = cancel and not first
        self.check_tx([bytes((6, 0, 0, 2, 11, 0))] if ack else [], gui_depth=int(replaced))
        expected = first + int(replaced and bool(first or new))
        v.require(self.load(self.record+12) == expected and self.load(GATE) == int(not ack) and
                  self.load(PM+28) == (SHUTDOWN if expected else 0xffffffff) and
                  not self.queued and not self.load(PM+24) and not self.acks and
                  list(self.fifo) == ([0] if replaced else []) and self.releases == 1 and
                  self.ring() == self.frozen and self.cpu.mem_read(PIXELS, 4*W*H) == pixels,
                  "residual property, stage, window or transfer mismatch")
        return expected


def main(out, rom, dest=None, *, profile=verify_v27):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, delivered, first, cancel, new in product(
            (False, True), (False, True), (False, True), (0, 1), (0, 1), (None, 0, 1)):
        label = f"{first}{cancel}" + (str(new) if new is not None else "")
        if dest and (thumb or not busy or delivered or label not in ("00", "000", "010", "111")):
            continue
        r = Mixed(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial, r.start_slot, r.trailer = 78, 79, 49, first
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
        r.start(pixels)
        pending = r.compare(pixels, cancel, new, delivered)
        if dest:
            snapshot(r, pixels, dest, "sender-cancel-"+label, profile.TAG)
        print("OBSERVED: mixed", label, "thumb" if thumb else "arm", busy, delivered,
              "outstanding", pending, "queued GUI", r.load(GUI+12), "sender", r.load(GATE))
    print("LIMIT: input values and delivery timing are supplied. Stop before any execute.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
