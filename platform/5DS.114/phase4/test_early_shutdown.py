# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Follow early stock shutdown while the first display is blocked."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE

from test_first_display import FirstDisplay, Waiting, STAGES
import test_v10
from test_v10 import LOG, expected_pixels, stock, v
from test_v12 import bundle
from test_v13 import BEGIN, INFO, EXECUTE, REQUEST, RECV, Blocked
from test_v18 import SCHEDULES, neutral, profile, snapshot


class Early(FirstDisplay):
    def prepare_refresh(self):
        # No ordinary key or refresh can be delivered to a blocked GUI.
        self.check_stage()

    def direct(self):
        self.stop_at = None
        self.frozen = self.ring()
        self.protect_ring(UC_PROT_NONE)
        self.protect_pixels(UC_PROT_NONE)
        self.check_stage()
        self.case = "normal"
        create = self.create(EXECUTE if self.abort else REQUEST)
        producer = [(LOG, (0x85, 3), 0), *self.notify(int(self.abort))]
        if self.abort:
            self.call(0xfe0f2aa7, (0,), 1, INFO, *create,
                      (0xfe52a4cc, (0x8c,), 0), *self.suspend(),
                      (0xfe46d90c, (400, 0xfe0f2a81, 0xfe0f2a81, 0), 0))
            self.media_done()

            # Pause at the next receive with the direct reply already
            # queued. Continue that same task and stack in finish().
            def hold(*_):
                raise Blocked

            try:
                self.call(0xfe0fce89, (self.seq,), None, *self.stage(0), *producer,
                          (RECV, (self.q, None, 0), hold))
            except Blocked:
                self.save_task()
            else:
                raise AssertionError("expected abort task at receive")
        else:
            self.call(0xfe0f2b4d, (0,), 1, BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0), *create, *producer)
        v.require(list(self.fifo) == [int(self.abort)] and not self.load(self.seq+32)
                  and not self.handoffs and not self.pending, "missing early response")
        self.check_stage()


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, abort, lost in product((False, True), STAGES, (False, True), (False, True)):
        if dest and (thumb or hold != "frame" or lost):
            continue
        mode = "thumb" if thumb else "arm"
        route = "abort" if abort else "normal"
        r = Early(data, packets, thumb, *SCHEDULES[0])
        r.hold = hold
        try:
            r.start(pixels)
        except Waiting:
            v.require(STAGES[r.index] == hold, "wrong wait")
        else:
            raise AssertionError("missing display wait")
        frozen = r.ring()
        r.prepare(data[0], abort)
        r.direct()
        r.finish(lost=lost, window_open=False)
        r.check_stage()
        v.require(r.handoffs == [0x0100180f] and len(r.writes) == 2 and r.ring() == frozen,
                  "unexpected transfer or early display change")
        if lost:
            print("LIMIT: pre-GUI", mode, hold, route, "one TX, timeout and termination request")
        else:
            print("PASS: pre-GUI", mode, hold, route, "one TX and exit")
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "pre-gui-" + route, profile.TAG)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
