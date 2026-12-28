# SPDX-License-Identifier: GPL-2.0-or-later
"""V32. Force progress beyond the missing notification to check stock-only GUI handling."""
from itertools import product
from pathlib import Path
import sys

from test_manager_failure import (Beyond, FLAGS, HEADER, MACHINE, Ordered, PM, SEQ, STATE,
                                  TABLE, bundle, expected_pixels, neutral, snapshot, stock, v)
from test_registration_order import STAGE
import test_v10
from test_v10 import ALLOC, Boot, GUI, H, PIXELS, READY, STOP_EVENT, W, WIN
from test_v11 import Passive
import verify_v31
import verify_v32

CASES = ("task", "buffer", "no-callback", "no-mask", "wrong-callback", "wrong-mask")
BAD = {"no-callback": (0, 0), "no-mask": (4, 0), "wrong-callback": (0, 0xfe0f15c5),
       "wrong-mask": (4, 0x200)}


class Forced(Beyond):
    legacy = False

    def prepare(self, rom, abort=False):
        # No property registration or shutdown services are injected.
        pass

    def register(self, index, count):
        calls = super().register(index, count)
        if self.failure:
            # Assume the post reports success even with the residual word.
            entry, args, result = calls[-1]
            calls[-1] = entry, (self.load(PM+4), *args[1:]), result
        return calls

    def advance(self, index, services):
        if index == 0:
            services = self.initial_steps(accepted=True)
        if index == 1:
            # The harness explicitly supplied both bits, including 8.
            # There is no claim that a failed manager can do so.
            if self.point in BAD:
                offset, value = BAD[self.point]
                self.store(HEADER+offset, value)
        Ordered.advance(self, index, services)
        if index == 1:
            v.require(self.load(STAGE) == self.stock_stage and not self.load(0x4914) and
                      not self.load(self.s["lifecycle"]), "unexpected tracking during startup")
            claimed = self.legacy and self.load(STATE) == MACHINE
            v.require(self.load(self.s["machine"]) == (MACHINE if claimed else 0) and
                      self.load(MACHINE+16) == (self.s["actions"] if claimed else
                                                TABLE if self.load(STATE) else 0),
                      "unexpected action table ownership")
            if not self.legacy:
                v.require(self.load(self.s["manager_start"]) == 2, "unverified start accepted")
            if self.restore:
                self.store(HEADER, 0xfe0f15bd)
                self.store(HEADER+4, 8)

    def drive(self, entry, stop, sequence):
        # With no ML window allocation, the next stock receive is the boundary.
        if entry and stop == ALLOC and not self.legacy:
            stop = STOP_EVENT
        return super().drive(entry, stop, sequence)

    def open_window(self, pixels, drop):
        if self.legacy:
            return Passive.open_window(self, pixels, drop)
        self.check_idle()
        return False

    def check_idle(self):
        v.require(self.load(READY) == 1 and self.load(self.s["manager_start"]) == 2 and
                  not any(self.load(x) for x in (self.s["attempted"], self.s["lifecycle"],
                          self.s["machine"], self.s["owner"], self.panel+4, self.panel+8, WIN,
                          GUI+12, 0x4908, 0x4918, 0x4914)) and
                  "paint" not in self.invocations and
                  self.cpu.mem_read(PIXELS, 4*W*H) == test_v10.BACKGROUND,
                  "ML intervened on a rejected start")

    def forward(self, param):
        Boot.start(self, test_v10.BACKGROUND)
        # Use the original producers and GUI task. Stop at Canon's controller
        # send service, without inventing a sequencer or subscriber reply.
        for kind, value in ((0, 8), (3, param)):
            receive, handlers = Boot.event(self, kind, value)
            self.drive(None, STOP_EVENT, [receive, *handlers])
            self.check_idle()


def main(out, rom, dest=None, *, legacy=False, profile=verify_v32):
    if dest:
        neutral()
    data = bundle(out, rom, verify_v31 if legacy else profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for name, thumb, ten, restore in product(CASES, FLAGS, FLAGS, FLAGS):
        for param in ((0x15,) if legacy else (0x15, 0x20)):
            if dest and (thumb or not ten or not restore or param != 0x15):
                continue

            class Schedule(Forced):
                point, ten_first = name, ten
                failure = name if name in ("task", "buffer") else None
                seen = []

            Schedule.legacy, Schedule.restore = legacy, restore
            r = Schedule(data, packets, thumb, 0, True)
            if legacy:
                Boot.start(r, pixels)
                label = "unguarded-"
            else:
                r.forward(param)
                label = "passive-"
            if dest:
                snapshot(r, pixels if legacy else test_v10.BACKGROUND, dest, label+name, profile.TAG)
            print("CONTROL: forced", label+name, thumb, ten, restore, hex(param))
    print("LIMIT: synthetic success for every startup send and completion. No physical reachability claim.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
