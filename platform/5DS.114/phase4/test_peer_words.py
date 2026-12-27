# SPDX-License-Identifier: GPL-2.0-or-later
"""V28. Compare serial data words with changes in local GUI scheduling."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ

from test_cancel_controller import EXECUTE
from test_peer_link import (GUI, HALF, IN, OUT, SCHEDULES, Serial, bundle, expected_pixels,
                            neutral, snapshot, stock, v, verify_v28)
from test_sender_followup import ACK, STATE_TWO


class Trace(Serial):
    defer_edge = False

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.samples, self.outputs = [], []
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.sample, begin=IN, end=IN+3)

    def sample(self, cpu, access, addr, size, value, unused):
        v.require(addr == IN and size == 4, "unexpected input register read")
        self.samples.append(self.load(IN))

    def observe(self, cpu, access, addr, size, value, unused):
        super().observe(cpu, access, addr, size, value, unused)
        if addr == OUT:
            self.outputs.append(value)

    def compare_order(self, pixels, order, new):
        first = self.trailer
        if order == "queued":
            # Service the original callback and queue the local response.
            # Offer incoming words before any request to clock that response.
            self.first_reply()
            self.trailer = 0
            self.incoming(4, self.cancel_steps())
            self.trailer = new
            self.replace(False)
            self.check_tx([ACK if first else STATE_TWO], gui_depth=1)
            v.require(not self.fifo and self.load(EXECUTE+32) == 0x8000,
                      "replacement did not wait for its GUI event")
        else:
            self.compare(pixels, 0, new, order == "delivered")
            self.check_tx([], gui_depth=1)
            v.require(list(self.fifo) == [0] and not self.load(EXECUTE+32),
                      "old notification did not advance the replacement")
        # The serial handler reads a stable input register twice per word.
        expected = [0x605, 0x20b, first, 0x605, 0x20b, 0x400, 0x605, 0x20b, new]
        v.require(self.samples == [n for n in expected for _ in range(2)] and
                  self.outputs == [0]*9 and self.serial_frames == 3 and
                  self.releases == 1 and self.ring() == self.frozen and not self.ops,
                  "different transfer, release count or display state")
        return tuple(zip(self.samples[::2], self.outputs))


def main(out, rom, dest=None, *, profile=verify_v28):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, first, new in product((False, True), (False, True), (0, 1), (0, 1)):
        if dest and (thumb or not busy or new):
            continue
        traces = set()
        for order in ("early", "delivered", "queued"):
            r = Trace(data, packets, thumb, *SCHEDULES[0])
            r.initial, r.rx_initial, r.start_slot, r.trailer = 78, 79, 49, first
            r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
            r.start(pixels)
            traces.add(r.compare_order(pixels, order, new))
            if dest:
                snapshot(r, pixels, dest, f"words-{order}-{first}", profile.TAG)
            print("OBSERVED: serial words", order, "thumb" if thumb else "arm",
                  busy, first, new, "advanced", bool(r.fifo))
        v.require(len(traces) == 1, "input or output words differ between schedules")
    print("LIMIT: only the first nine word pairs are compared. Timing and sideband signals can differ.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
