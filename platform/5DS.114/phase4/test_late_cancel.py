# SPDX-License-Identifier: GPL-2.0-or-later
"""Cancel after GUI readiness. Verify stock input delivery and the deferred attempt."""
from itertools import product
from pathlib import Path
import sys

import test_v10
from test_guard_wake import (ALLOC, GUI, Guard, H, MANAGER, PIXELS, SCHEDULES, STAGES, STOP_EVENT,
                             W, WIN, bundle, expected_pixels, neutral, profile, snapshot, stock, v)
from test_start_cancel import Cancel, IDLE, REQUESTED, power_state
from test_v10 import DISPLAY, FREE, RW
from test_v12 import LOCK, ORIGINAL


class Late(Guard, Cancel):
    def during_wait(self):
        gui = self.code.copy()
        self.start_request()
        self.release(gui)

    def input_event(self, key, opening=False):
        receive, canon = self.event(0, key)
        steps = [receive, *LOCK, *canon, *LOCK]
        if opening:
            steps.append((ALLOC, (48,), WIN))
        self.drive(None, STOP_EVENT, self.allocator(steps))
        v.require(not self.load(GUI+12) and self.load(DISPLAY+0x24) == ORIGINAL and
                  not self.load(self.s['owner']) and self.ring() == self.frozen and
                  not self.writes and not self.handoffs, "input or traffic changed")

    def resume_after_cancel(self, pixels, count, key, dest):
        self.opened(pixels)
        self.protect_ring(RW)
        self.protect_pixels(test_v10.UC_PROT_READ)
        for _ in range(count):
            self.input_event(8)
            self.check_absent()
            v.require(power_state(self) == REQUESTED and self.load(self.s["deferred"]) == 1,
                      "lost the pending request")
        if dest:
            snapshot(self, test_v10.BACKGROUND, dest, "cancel-pending", self.profile.TAG)
        self.cancel()
        self.check_absent()
        v.require(self.load(self.s["deferred"]) == 1, "opened without GUI input")
        opening = key == 8
        if opening:
            self.protect_pixels(RW)
        self.input_event(key, opening)
        v.require(self.load(self.s["attempted"]) == 1 and not self.load(self.s["deferred"])
                  and power_state(self) == IDLE, "failed to consume the opportunity")
        self.input_event(8)
        if opening:
            v.require(self.load(self.panel+4) == 1 and self.load(MANAGER+12) == WIN and
                      self.load(WIN) and self.cpu.mem_read(PIXELS, 4*W*H) == pixels,
                      "wrong deferred menu or paint count")
            if dest:
                snapshot(self, pixels, dest, "cancel-resumed", self.profile.TAG)
            receive, canon = self.event(0, 6)
            self.drive(None, STOP_EVENT, self.allocator(
                [receive, (FREE, (WIN,), 0), *LOCK, *canon, *LOCK]))
            v.require(not self.load(WIN) and not self.load(GUI+12) and
                      self.load(MANAGER+12) == test_v10.ROOT and self.ring() == self.frozen and
                      self.cpu.mem_read(PIXELS, 4*W*H) == test_v10.BACKGROUND,
                      "late menu did not dismiss cleanly")
        else:
            self.check_absent()


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, count, key in product((False, True), STAGES, (0, 1, 4), (8, 6, 11, 0x50)):
        if dest and (thumb or wait != "frame" or count != 4 or key != 8):
            continue
        r = Late(data, packets, thumb, *SCHEDULES[0])
        r.profile = profile
        r.source, r.pause_at, r.capture = data[0], wait, None
        r.slots, r.skip, r.when, r.point = 2, False, "native", "owner"
        r.start(pixels)
        r.resume_after_cancel(pixels, count, key, dest)
        print("PASS: late cancel", "thumb" if thumb else "arm", wait, count, key)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
