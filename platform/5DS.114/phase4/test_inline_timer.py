# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4. Inline file reply and a timer unlinked before its callback."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE

from test_file_busy import BUSY, FLAGS, FM, bundle, expected_pixels, neutral, profile, snapshot, stock, v
from test_post import WAITER
from test_v10 import LOG, WIN
from test_v17 import CLOCK, Deferred, LOCK, NODE


class Inline(Deferred):
    def setup_power(self, rom, abort):
        # V17's post-paint fixture normally enables the second media flag.
        super().setup_power(rom, abort)
        self.store(FLAGS[1], 0)
        v.require(abort and not any(self.load(x) for x in (*FLAGS, FM+0x50, BUSY)),
                  "expected the inline file path")

    def suspend(self):
        return [(LOG, (0x24, 22), 0), *self.notify(0)]

    def media_done(self):
        v.require(list(self.fifo) == [0] and self.load(BUSY) == 1 and not self.media,
                  "unexpected inline callback or worker")

    def recovered(self, pixels, waits, early):
        if early:
            self.case = "removed"
            self.store(CLOCK, self.load(CLOCK)+400)
            self.remove_timer()
        self.display_back(pixels, "removed", waits)
        if not early:
            # Short display waits can end before the timer is due.
            self.store(CLOCK, max(self.load(CLOCK), self.load(NODE+20)-10))
            self.remove_timer()
        self.receive_abort(False)
        self.check_wait(early)

    def finish_timer(self, early, before_exit):
        self.resume_timer(*self.notify(1), (0xfe3f3e0c, (0x8c, 22), 0),
                          LOCK[0], (0xfe3f3daa, (0x99,), 0))
        v.require(list(self.fifo) == [1] and not self.load(self.seq+32) and not self.writes,
                  "missing or duplicate timer response")
        if early and before_exit:
            self.cycle(cancel=True, prior_fifo=(1,))
        self.finish()
        v.require(len(self.writes) == 2 and self.handoffs == [0x0100180f] and
                  self.load(BUSY) == 1 and not self.delivered and self.load(WIN),
                  "wrong transfer, file state or controller post")
        if early and not before_exit:
            # Model the task's retirement. The original queue and task
            # fixtures have no scheduler to update this status for us.
            self.store(WAITER+72, 0xff00)
            self.cpu.mem_protect(self.seq, 4096, UC_PROT_NONE)
            self.cycle(cancel=True, prior_writes=tuple(self.writes))
        self.check_wait(False)
        v.require(self.ring() == self.frozen and not self.delivered and self.load(BUSY),
                  "unexpected display, controller or file activity")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    rom, core, symbols, _, _ = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(core, symbols), stock(rom)
    for waits, timing in product((2, 9, 20, 33), ("late", "posted", "retired")):
        early = timing != "late"
        for delay in ((0, 1, 8, 64) if early else (0,)):
            if dest and (waits, timing, delay) != (20, "retired", 8):
                continue
            r = Inline(rom, core, symbols, packets)
            r.start(pixels)
            r.prepare(rom, True)
            r.use_timer = True
            r.begin()
            r.recovered(pixels, waits, early)
            for i in range(delay):
                r.cycle(key=3 if i % 8 == 1 else None)
            if dest:
                snapshot(r, pixels, dest, "timer-held", profile.TAG)
            r.finish_timer(early, timing == "posted")
            if dest:
                snapshot(r, pixels, dest, "timer-released", profile.TAG)
            print("PASS: inline timer", timing, "waits", waits, "receives", delay,
                  "one transfer, no duplicate dispatch")
    print("LIMIT: timer delivery and task retirement are scheduled by the harness.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
