# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Stop at the first startup error, before any assertion handler."""
from itertools import product
from pathlib import Path
import sys

from test_startup_services import (ALLOC, FM, GUI, LOG, Ordered, POWER, READY, SEQ, STAGE,
                                   SCHEDULES, bundle, profile, stock, v)


class Observed(Exception):
    """The expected diagnostic boundary was reached."""


class Unavailable(Ordered):
    def __init__(self, data, packets, thumb, failure):
        self.failure = failure
        super().__init__(data, packets, thumb, *SCHEDULES[0])

    def stop(self, *_):
        v.require(not self.pending and not self.posts and self.load(SEQ+28) == 2 and
                  self.load(SEQ+32) == 0x106080 and not self.load(GUI+0x30) and
                  not self.load(READY) and not self.load(0x4914) and
                  not self.load(0x4934), "unexpected startup progress")
        expected = FM if self.failure == "power-post" else 0
        v.require(self.load(0x50b0) == expected, "unexpected file object publication")
        raise Observed

    def file_setup(self):
        calls = super().file_setup()
        if self.failure == "manager":
            self.store(0x511c, 0)
            i = next(i for i, call in enumerate(calls) if call[0] == ALLOC)
            return [*calls[:i+1], (0xfe54d084, (None, None, 0x1ba), self.stop)]
        if self.failure in ("first-post", "power-post"):
            i = next(i for i, (pc, args, _) in enumerate(calls)
                     if pc == STAGE and (self.failure == "first-post" or args[3] == POWER))
            return [*calls[:i], (*calls[i][:2], 1),
                    (0xfe54d084, (None, None, 0x38), self.stop)]
        if self.failure == "file-allocation":
            i = calls.index((0xfe464784, (0x24, 0x2b8), FM))
            return [*calls[:i], (*calls[i][:2], 0), (LOG, (0x8b, 6, None, 0x82100005), self.stop)]
        raise ValueError("unknown service case")


def main(out, rom_path, *, profile=profile):
    data = bundle(out, rom_path, profile)
    packets = stock(data[0])
    cases = ("manager", "first-post", "file-allocation", "power-post")
    for thumb, failure in product((False, True), cases):
        try:
            Unavailable(data, packets, thumb, failure)
        except Observed:
            boundary = "error log" if failure == "file-allocation" else "assertion"
            print("LIMIT:", "thumb" if thumb else "arm", failure, boundary, "before GUI")
        else:
            raise AssertionError("missed startup diagnostic")
    print("LIMIT: no assertion handler, later recovery or physical failure rate modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
