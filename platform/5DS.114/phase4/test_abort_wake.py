# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4. Compare direct and queued abort across the first paint."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE

from test_gui_start import QUEUE, RING
from test_shutdown_wake import (BUSY, During, EXECUTE, GUI, H, INFO, PIXELS, STAGES,
                                SCHEDULES, W, WIN, bundle, expected_pixels, neutral,
                                profile, snapshot, stock, v)
from test_v10 import FREE, words
from test_v13 import CTRL, MUTEX, RECV


class Abort(During):
    def during_wait(self):
        gui_code = self.code.copy()
        self.prepare(self.source, True)
        if self.point == "direct":
            self.direct()
        else:
            self.frozen = self.ring()
            self.protect_ring(UC_PROT_NONE)
            self.protect_pixels(UC_PROT_NONE)
            self.case = "normal"
            self.call(0xfe0f2aa7, (0,), 1, INFO, *self.create(EXECUTE),
                      (0xfe52a4cc, (0x8c,), 0), *self.suspend(),
                      (0xfe46d90c, (400, 0xfe0f2a81, 0xfe0f2a81, 0), 0))
        self.release(gui_code)

    def deliver(self):
        self.event_ptr = RING + self.load(GUI+0x28)*16
        self.pause([*self.stage(0), *self.producer()], 0x8000)
        v.require(self.load(GUI+12) == 1 and self.cpu.mem_read(self.event_ptr, 8) ==
                  words(3, 0x20) and not self.delivered, "abort was not queued")

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        release = [(FREE, (WIN,), 0)] if self.expect_window else []
        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive),
                                               *release, *self.ctrl_service()]))
        v.require(not self.load(GUI+12) and not self.load(WIN) and self.delivered and
                  not self.fifo and not self.writes and self.load(self.seq+32) == 0x8000,
                  "wrong abort consumption or premature transfer")

    def settle(self, pixels):
        self.opened(pixels)
        if self.point == "direct":
            v.require(list(self.fifo) == [1] and not self.delivered, "missing direct reply")
            self.end(pixels, False)
            return
        if self.active:
            v.require(self.media == (0xfe0f2a9d, 0x80) and self.load(BUSY) == 1 and
                      self.load(self.seq+32) == 0x80 and not self.fifo, "lost file wait")
        if self.point == "silent":
            return
        self.media_done()
        self.deliver()
        if self.point == "missing":
            # Follow the controller's early return when no listener is installed.
            v.require(not self.load(0xda74), "unexpected controller")
            self.code += [(0xfe61b1a2, 0xfe61b1b0), (0xfe61b29c, 0xfe61b29e),
                          (0xfe61b302, 0xfe61b306)]
            self.call(0xfe61b1a3, self.delivered, 0)
            v.require(self.load(self.seq+32) == 0x8000 and not self.writes and
                      not self.fifo and not self.handoffs, "invented controller reply")
        else:
            # Supply the same idle controller as the older post-paint tests.
            for addr, value in [(0xda6c, MUTEX), (0xda74, CTRL), (0xd2a0, CTRL),
                                (0xd2b4, 23), (CTRL, 0xfe6dd797)]:
                self.store(addr, value)
            self.controller()
            v.require(list(self.fifo) == [1] and not self.load(self.seq+32), "missing reply")
            self.finish_transfer(self.point == "lost", False)
            self.check_service()
            v.require(self.handoffs == [0x0100180f] and len(self.writes) == 2, "wrong transfer")
        v.require(not self.load(WIN) and self.ring() == self.frozen and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "unexpected screen update")
        if self.capture:
            snapshot(self, pixels, self.capture, self.prefix+"-closed", profile.TAG)


def main(out, rom_path, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, when, point in product(
            (False, True), STAGES, ("before", "linked", "after"),
            ("direct", "silent", "missing", "worker", "inline", "lost")):
        if dest and (thumb or wait != "frame" or when != "linked" or point != "worker"):
            continue
        r = Abort(data, packets, thumb, *SCHEDULES[0])
        r.source, r.pause_at, r.capture, r.prefix = data[0], wait, dest, "abort-wake"
        r.slots, r.skip, r.when, r.point = (0 if point == "inline" else 2), False, when, point
        r.start(pixels)
        r.settle(pixels)
        print("PASS: abort wake", point, "thumb" if thumb else "arm", wait, when,
              "transfers", len(r.handoffs), "open", bool(r.load(WIN)))
    print("LIMIT: timer expiry not injected. Missing replies are bounded observation stops.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
