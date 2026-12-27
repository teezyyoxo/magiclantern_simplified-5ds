# SPDX-License-Identifier: GPL-2.0-or-later
"""V23. Resume the same GUI while shutdown owns the first menu opportunity."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE

import test_v10
import verify_v23 as profile
from test_abort_wake import Abort
from test_bridge_wake import ABORT, PM, SHUTDOWN, Aborting, Normal
from test_shutdown_wake import (During, GUI, H, PIXELS, READY, SCHEDULES, SEQ, STAGES, W,
                                WIN, bundle, expected_pixels, neutral, snapshot, stock, v)
from test_start_cancel import REQUESTED, power_state
from test_v10 import ALLOC, MANAGER, ROOT, STOP_EVENT


class Guard:
    expect_window = False

    def drive(self, entry, stop, sequence):
        # A successful suppression returns straight to the next receive.
        # No allocation or free is permitted on this path.
        if entry:
            v.require(stop == ALLOC, "unexpected startup boundary")
            stop = STOP_EVENT
        super().drive(entry, stop, sequence)

    def open_window(self, pixels, drop):
        self.check_absent()
        return False

    def check_absent(self):
        v.require(self.load(READY) == 1 and not self.load(GUI+12) and
                  self.load(MANAGER+12) == ROOT and not self.load(ROOT+40) and
                  not self.load(WIN) and self.load(0x5174) == 48 and
                  not any(self.load(self.panel+i) for i in (0, 4, 8)) and
                  self.cpu.mem_read(PIXELS, 4*W*H) == test_v10.BACKGROUND,
                  "unexpected window, paint or changed root")

    def capture_wait(self):
        pass

    def opened(self, pixels):
        self.check_absent()
        pending = power_state(self)
        v.require(self.stopped and self.index == 3 and self.load(SEQ+32) == 0x201000 and
                  self.before == self.state() and any(pending) and
                  self.load(self.s["deferred"]) == int(pending == REQUESTED) and
                  self.load(self.s["attempted"]) == int(pending != REQUESTED),
                  "guard or power state changed on wake")
        self.code = self.power_code
        self.frozen = self.ring()
        self.protect_ring(UC_PROT_NONE)
        self.protect_pixels(UC_PROT_NONE)

class RequestGuard(Guard, During):
    pass


class AbortGuard(Guard, Abort):
    pass


class RegisteredRequest(Guard, Normal):
    pass


class RegisteredAbort(Guard, Aborting):
    pass


def outcomes(abort, native):
    points = ("direct", "missing") if abort else ("returned",)
    if not abort and not native:
        points += ("owner",)
    return ("worker", "inline", "silent", "lost", *points)


def check_owner(r):
    pending = r.point in ("silent", "missing")
    if r.abort and not pending:
        r.acknowledge()
    expected = [(10, ABORT, 0)] if r.abort else [(10, SHUTDOWN, 0), (10, SHUTDOWN, 3)]
    v.require(r.routes[2:] == expected and not r.acks and
              r.load(PM+28) == (r.prop if pending else 0xffffffff) and
              r.load(r.record+12) == int(pending), "pending owner or acknowledgement")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, when, abort in product(
            (False, True), STAGES, ("before", "linked", "after", "native"), (False, True)):
        native = when == "native"
        kind = "abort" if abort else "normal"
        if native:
            cls = RegisteredAbort if abort else RegisteredRequest
        else:
            cls = AbortGuard if abort else RequestGuard
        for point in outcomes(abort, native):
            if dest and (thumb or wait != "frame" or when not in ("linked", "native") or
                         point not in ("worker", "owner", "direct")):
                continue
            r = cls(data, packets, thumb, *SCHEDULES[0])
            r.source, r.pause_at, r.capture = data[0], wait, None
            r.slots, r.skip, r.when, r.point = (0 if point == "inline" else 2), False, when, point
            r.start(pixels)
            r.settle(test_v10.BACKGROUND)
            if native:
                check_owner(r)
            r.check_absent()
            sent = int(point not in ("silent", "owner", "missing"))
            v.require(len(r.handoffs) == sent and len(r.writes) == 2*sent and
                      r.ring() == r.frozen, "unexpected transfer or display traffic")
            if dest:
                name = f"guard-{when}-{kind}-{point}"
                snapshot(r, test_v10.BACKGROUND, dest, name, profile.TAG)
            print("PASS: guarded wake", kind, point, "thumb" if thumb else "arm", wait,
                  when, "transfers", sent, "no window")
    print("LIMIT: peer input, file replies and interrupts are modeled. Lost TX still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
