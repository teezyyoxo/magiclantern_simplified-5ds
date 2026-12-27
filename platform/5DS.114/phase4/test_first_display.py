# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Separate the first three display waits from the loader exchange."""
from pathlib import Path
import sys

import test_v10
from test_lcd import EVENT
from test_v10 import DISPLAY, GUI, READY, WIN, expected_pixels, stock, v
from test_v12 import ORIGINAL, before_ready, bundle
from test_v18 import SCHEDULES, Startup, neutral, profile, snapshot

STAGES = ("ring", "sync", "frame")


class Waiting(Exception):
    """Harness stop at the inner wait. No simulated kernel return."""


class FirstDisplay(Startup):
    def frame(self, *args, **kwargs):
        # Retain the frame fixture's packet checks but defer its reply
        # until the first wait. No second frame is requested here.
        return super().frame(*args, stalls=1, **kwargs)

    def drive(self, entry, stop, sequence):
        if entry:
            # Execute the event wait veneer and its timeout conversion.
            # Leave event clear and the inner kernel as service fixtures.
            self.code.extend([(0x2da4, 0x2e26), (0xfe3f43d0, 0xfe3f43d4)])
            self.index = 0
            steps = []
            for addr, args, result in sequence:
                if addr == 0xfe3f43d0:
                    v.require(args == (EVENT, 1, 0), "unexpected boot event wait")
                    steps.append(self.waiting(result))
                elif addr == 0xfe24d1d0 and result == self.synchronize:
                    # Defer the command 3 reply just like the frame reply.
                    steps.extend([(addr, args, lambda channel: 0), self.waiting(result),
                                  (0xfe3f43c8, (EVENT, 1), 0)])
                else:
                    steps.append((addr, args, result))
            sequence = steps
        super().drive(entry, stop, sequence)

    def check_stage(self):
        v.require(self.load(DISPLAY + 0x10) == self.index and
                  self.load(DISPLAY + 0x28) == max(0, self.index-1) and
                  self.load(DISPLAY + 0x24) == ORIGINAL, "unexpected display progress")
        v.require(not any(self.load(addr) for addr in (
            READY, GUI + 12, self.s["attempted"], self.s["owner"], self.panel + 4,
            self.panel + 8, WIN)), "early GUI ownership or window")

    def waiting(self, callback):
        def observe(handle, mask, flags, dst, timeout):
            self.check_stage()
            if STAGES[self.index] == self.hold:
                raise Waiting
            if self.index == 1:
                callback(0)
            elif self.index == 2:
                callback(EVENT, 1, 0)
            self.index += 1
            self.store(dst, 1)
            return 0

        # A null timeout argument is what the stock wait passes here.
        return (0x1ba8, (EVENT >> 1, 1, 0, None, 0), observe)


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb in (False, True):
        mode = "thumb" if thumb else "arm"
        for hold in (*STAGES, None):
            r = FirstDisplay(data, packets, thumb, *SCHEDULES[0])
            r.hold = hold
            try:
                r.start(pixels)
            except Waiting:
                v.require(hold == STAGES[r.index], "wrong wait")
                if dest and hold == "frame" and not thumb:
                    snapshot(r, test_v10.BACKGROUND, dest, "before-shoot", profile.TAG)
                # Separate task fixture. Neither callback resumes the GUI.
                frozen = r.ring()
                before_ready(r, queued=0)
                r.check_stage()
                v.require(r.ring() == frozen, "early callback changed the ring")
                print("LIMIT:", mode, hold, "no GUI wake supplied, direct callbacks only")
            else:
                v.require(hold is None and r.index == 3 and r.load(READY) == 1,
                          "first display wait skipped")
                if dest and not thumb:
                    snapshot(r, pixels, dest, "display-ready", profile.TAG)
                print("PASS:", mode, "ring, sync and first frame answered, Shoot open")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
