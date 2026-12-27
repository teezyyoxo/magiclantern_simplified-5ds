# SPDX-License-Identifier: GPL-2.0-or-later
"""Cancel a normal request via the registered property before GUI startup returns."""
from itertools import product
from pathlib import Path
import sys

import test_v10
from test_bridge_wake import Normal, PM, SHUTDOWN
from test_shutdown_wake import (BEGIN, INFO, SCHEDULES, STAGES, bundle, expected_pixels,
                                neutral, profile, snapshot, stock, v)
from test_v13 import LOG, REQUEST


def power_state(r):
    # Read only the three sequence slots and the normal request flag.
    return tuple(r.load(p) for p in (0x4908, 0x490c, 0x4910, 0x4918))


IDLE = (0, 0, 0, 0)
REQUESTED = (REQUEST, 0, 0, 1)


class Cancel(Normal):
    def start_request(self):
        self.prepare(self.source, False)
        v.require(power_state(self) == IDLE, "unexpected initial power state")
        self.direct()
        v.require(power_state(self) == REQUESTED, "missing normal request")
        self.run_request_task()
        v.require(power_state(self) == REQUESTED, "normal state cleared while awaiting owner")

    def cancel(self):
        # A distinct peer input. Exercise the original cancel and completion
        # callbacks, without clearing a sequence slot in the fixture.
        self.incoming(4, [BEGIN, INFO, (0xfe52a552, (0x8c,), 0), (LOG, (0, 5), 0),
                          (0xfe3f3f5a, (self.q, 0), 0), (0xfe5eccce, (), 0),
                          (0xfe5dfbc0, (0, 0), 0), INFO, self.property_done()])
        self.acknowledge()
        v.require(self.routes[2:] == [(10, SHUTDOWN, 0), (10, SHUTDOWN, 4)] and
                  power_state(self) == IDLE and self.load(PM+28) == 0xffffffff and
                  not self.load(self.record+12) and not self.acks and not self.fifo and
                  not self.handoffs and not self.writes, "incomplete cancellation")

    def during_wait(self):
        gui = self.code.copy()
        self.start_request()
        self.cancel()
        self.release(gui)

    def capture_wait(self):
        if self.capture:
            snapshot(self, test_v10.BACKGROUND, self.capture, "cancel-held", self.profile.TAG)


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, schedule in product((False, True), STAGES, SCHEDULES):
        if dest and (thumb or wait != "frame" or schedule != SCHEDULES[0]):
            continue
        r = Cancel(data, packets, thumb, *schedule)
        r.source, r.pause_at, r.capture, r.profile = data[0], wait, dest, profile
        r.slots, r.skip, r.when, r.point = 2, False, "native", "owner"
        r.start(pixels)
        r.capture = None
        r.opened(pixels)
        v.require(power_state(r) == IDLE and r.load(r.panel+4) == 1, "expected one paint")
        if dest:
            snapshot(r, pixels, dest, "cancel-shoot", profile.TAG)
        print("PASS: cancel before wake", "thumb" if thumb else "arm", wait, schedule[0])


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
