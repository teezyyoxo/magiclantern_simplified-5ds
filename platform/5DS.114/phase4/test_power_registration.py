# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Consume the six-property shutdown registration queued before the GUI."""
from itertools import product
from pathlib import Path
import sys

from test_startup_services import (ALLOC, Ordered, PM, POWER, SEQ, SCHEDULES, bundle,
                                   expected_pixels, neutral, profile, snapshot, stock, v, words)
from test_v10 import LOG, READY

TOKEN, RECORDS, VALUE = 0x3004200, 0x3004400, 0x3004800


class Registered(Ordered):
    def subscribe(self, *, oom=False):
        # Consume the request emitted by startup. Simulate empty property
        # records, preserving the actual callback, token and list operations.
        self.code += [(0xfe34ff1a, 0xfe35008a), (0xfe0f2c7a, 0xfe0f2d3c)]
        calls = [(ALLOC, (84,), TOKEN)]
        v.require(self.load(0x4934) == 1 and not self.load(0x4914),
                  "registration request absent or already delivered")
        if oom:
            self.call(0xfe34ff1b, (PM, POWER), 0, (ALLOC, (84,), 0),
                      (LOG, (0, 6, None, 0xa68), 0))
            v.require(not self.load(0x4914), "token appeared after failed allocation")
            return
        for i in range(6):
            key = self.load(POWER + 16 + 4*i)
            addr = RECORDS + 64*i
            self.store(addr, key)
            self.store(addr+28, addr+28)
            self.store(addr+32, addr+28)
            calls.append((0xfe34d5e6, (key,), addr))
        self.call(0xfe34ff1b, (PM, POWER), self.load(0xa2c8), *calls,
                  (0xfe3f4520, (POWER,), 0))
        v.require(self.load(0x4914) == TOKEN and
                  self.cpu.mem_read(TOKEN, 12) == words(6, 0xfe0f2c7b, 0),
                  "no token or wrong subscriber")
        for i in range(6):
            record = RECORDS + 64*i + 28
            node = TOKEN + 12 + 12*i
            v.require(self.load(record) == self.load(record+4) == node and
                      self.cpu.mem_read(node, 12) == words(record, record, TOKEN),
                      "incomplete subscriber list")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, case in product((False, True), ("before", "after", "oom", "absent")):
        r = Registered(data, packets, thumb, *SCHEDULES[0])
        r.hold = None
        if case in ("before", "oom"):
            r.subscribe(oom=case == "oom")
        r.start(pixels)
        v.require(r.load(READY) == 1 and r.load(SEQ+32) == 0x201000 and
                  r.load(0x4914) == (TOKEN if case == "before" else 0),
                  "wrong registration state at first paint")
        if dest and not thumb and case in ("oom", "before"):
            name = "registered" if case == "before" else "no-token"
            snapshot(r, pixels, dest, name, profile.TAG)
        if case == "after":
            r.subscribe()
            v.require(r.load(SEQ+32) == 0x201000 and r.load(READY) == 1, "late completion")
        print("PASS:", "thumb" if thumb else "arm", "first paint, registration", case)
    print("LIMIT: a painted menu does not prove delivery of the shutdown registration.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
