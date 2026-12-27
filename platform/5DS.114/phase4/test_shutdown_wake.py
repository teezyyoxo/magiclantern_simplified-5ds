# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Resume the same GUI while normal shutdown is in progress."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE

import test_v10
from test_display_wake import Wake
from test_file_busy import BUSY
from test_owner_reply import Owner
from test_power_inbox import STAGES, SCHEDULES, bundle, expected_pixels, neutral, snapshot, stock, v
from test_startup_services import SEQ
from test_static import W, H
from test_v10 import GUI, PIXELS, READY, WIN
from test_v13 import BEGIN, INFO, EXECUTE, ADAPTER, RW
import verify_v22 as profile


class During(Wake, Owner):
    expect_window = True

    def during_wait(self):
        # Retain the GUI service boundaries while borrowing the CPU for
        # the property and file tasks. Their RAM and queues remain shared.
        gui_code = self.code.copy()
        self.prepare(self.source, False)
        self.direct()
        self.run_request_task()
        if self.point != "owner":
            self.update(3, [BEGIN, INFO, *self.create(EXECUTE), *self.notify(0)])
            self.pause([*self.stage(0), ADAPTER, *self.notify(1), *self.stage(1),
                        *self.suspend()], 0x80)
            if self.point in ("returned", "inline"):
                self.media_done()
        self.release(gui_code)

    def state(self):
        return (self.media, self.load(BUSY), None if self.point == "owner" else self.load(self.seq+32),
                tuple(self.fifo),
                tuple(self.handoffs), tuple(self.writes), self.load(self.record+12))

    def release(self, gui_code):
        self.before = self.state()
        v.require(not self.writes and not self.handoffs and self.load(SEQ+32) == 0x209000,
                  "unexpected transfer or startup transition before wake")
        self.power_code, self.code = self.code, gui_code
        self.protect_ring(RW)
        self.protect_pixels(RW)

    def capture_wait(self):
        if self.capture:
            snapshot(self, test_v10.BACKGROUND, self.capture, self.prefix+"-held", profile.TAG)

    def opened(self, pixels):
        v.require(self.stopped and self.index == 3 and self.load(READY) == 1 and
                  self.load(SEQ+32) == 0x201000 and not self.load(GUI+12) and
                  self.load(WIN) and self.cpu.mem_read(PIXELS, 4*W*H) == pixels and
                  self.before == self.state(), "GUI wake changed power state or missed Shoot")
        self.code = self.power_code
        self.frozen = self.ring()
        self.protect_ring(UC_PROT_NONE)
        self.protect_pixels(UC_PROT_NONE)
        if self.capture:
            snapshot(self, pixels, self.capture, self.prefix+"-shoot", profile.TAG)

    def settle(self, pixels):
        self.opened(pixels)
        if self.point == "owner":
            v.require(not self.media and not self.fifo and not self.load(BUSY) and
                      not self.acks and len(self.routes) == 1, "invented owner response")
            return
        if self.point not in ("returned", "inline"):
            v.require(self.media == (0xfe0f2a27, 0x80) and self.load(BUSY) == 1 and
                      self.load(self.seq+32) == 0x80 and not self.fifo, "file wait lost")
            if self.point == "silent":
                return
            self.media_done()
        self.end(pixels, self.point == "lost")

    def end(self, pixels, lost):
        self.finish_transfer(lost, self.expect_window)
        if not self.abort:
            self.check_ack(True)
        self.check_service()
        v.require(self.handoffs == [0x0100180f] and len(self.writes) == 2 and
                  self.ring() == self.frozen and bool(self.load(WIN)) == self.expect_window and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "transfer or window changed")
        if self.capture:
            snapshot(self, pixels, self.capture, self.prefix+"-exit", profile.TAG)


def main(out, rom_path, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, when, point in product(
            (False, True), STAGES, ("before", "linked", "after"),
            ("owner", "silent", "worker", "returned", "inline", "lost")):
        if dest and (thumb or wait != "frame" or when != "linked" or point != "worker"):
            continue
        r = During(data, packets, thumb, *SCHEDULES[0])
        r.source, r.pause_at, r.capture, r.prefix = data[0], wait, dest, "media"
        r.slots, r.skip, r.when, r.point = (0 if point == "inline" else 2), False, when, point
        r.start(pixels)
        r.settle(pixels)
        print("PASS: normal wake", point, "thumb" if thumb else "arm", wait, when,
              "transfers", len(r.handoffs), "window still open")
    print("LIMIT: GUI painted despite the pending shutdown. Lost interrupt means assertion, no retry.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
