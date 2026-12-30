# SPDX-License-Identifier: GPL-2.0-or-later
"""V66. Execute both directions of the selector-2 decision after each menu."""
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from test_startup_usb_status import (FLAGS, PNG, PROFILES, Publisher, Replay, bundle,
                                     expected_pixels, neutral, snapshot, stock, v, verify_v33)

RESULT, DEPTH, OTHER, THIRD = 0x9c40, 0x9c44, 0x9c48, 0x9c4c
EVENT_HANDLE, FIXTURE = 0x9cb0, 0x770006
DECISION, REQUEST, LOG = 0xfe3d7608, 0xfe3d73ca, 0xfe3f4530
GUARD, CLEAR_BIT, CHANGE, WAIT_BIT = 0xfe4187e4, 0xfe3f43c8, 0xfe465ce2, 0xfe3f43d0
PROPERTY, ON, OFF = 0x80020009, 0x4100005f, 0x41000000
PATHS = [(REQUEST, 0xfe3d7422), (0xfe3d743e, 0xfe3d764a)]
# Direction, initial depth, other two words, command (None if skipped),
# supplied wait result and response byte, expected return and depth.
CASES = [
    (1, 0, 0, 0, ON, 0, 0, 0, 1),
    (1, 0, 0, 0, ON, 9, 0, 1, 0),
    (1, 0, 0, 0, ON, 0, 1, 1, 0),
    (1, 1, 0, 0, None, 0, 0, 0, 2),
    (1, 0, 1, 0, None, 0, 0, 0, 1),
    (1, 0, 0, 1, None, 0, 0, 0, 1),
    (0, 2, 0, 0, None, 0, 0, 0, 1),
    (0, 0, 0, 0, None, 0, 0, 0, 0),
    (0, 1, 1, 0, None, 0, 0, 0, 0),
    (0, 1, 0, 1, OFF, 0, 0, 0, 0),
    (0, 1, 0, 0, OFF, 0, 0, 0, 0),
    (0, 1, 0, 0, OFF, 9, 0, 1, 1),
    (0, 1, 0, 0, OFF, 0, 1, 1, 1),
    (0, 1, 0, 0, OFF, 0, 2, 0, 0),
]


class Decision(Publisher):
    testing = False

    def step(self, cpu, pc, size, data):
        if self.testing:
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def services(self, direction, command, wait, response, result):
        def publish(key, data, length):
            v.require(self.load(data) == command, "property command")
            return 0

        def finish(handle, mask, timeout):
            self.store(RESULT, response)
            return wait

        yield GUARD, (0x32, 0), 0
        yield LOG, (0x42, 1, None, 2, direction), 0
        yield LOG, (0x42, 1, None, 2), 0
        if command is not None:
            yield CLEAR_BIT, (FIXTURE, 1), 0
            yield LOG, (0x42, 1, None, command), 0
            yield CHANGE, (PROPERTY, None, 4), publish
            yield WAIT_BIT, (FIXTURE, 1, 3000), finish
            if result:
                yield LOG, (0x42, 3, None, command, wait), 0
        yield LOG, (0x42, 3, None, 2), 0
        yield GUARD, (0x32, 1), 0

    def check_words(self, end, other, third):
        v.require((self.load(DEPTH), self.load(OTHER), self.load(THIRD)) == (end, other, third),
                  "selector-2 state")

    def exercise(self):
        if not any(lo <= DEPTH <= hi for lo, hi, _ in self.cpu.mem_regions()):
            self.cpu.mem_map(0x9000, 4096)
        saved = self.code
        self.code, self.testing = PATHS, True
        self.store(EVENT_HANDLE, FIXTURE)
        for direction, depth, other, third, cmd, wait, response, result, end in CASES:
            for addr, value in ((DEPTH, depth), (OTHER, other), (THIRD, third), (RESULT, 1)):
                self.store(addr, value)
            calls = self.services(direction, cmd, wait, response, result)
            Replay.call(self, DECISION | 1, (direction, 2), result, *calls)
            self.check_words(end, other, third)
        self.code, self.testing = saved, False


def check_frames(dest):
    names = {f"v66-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V66 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for label in PROFILES:
        class Probe(Decision):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.exercise()
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v66")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64 and len(CASES) == 14 and sum(row[4] is not None for row in CASES) == 8,
              "decision coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 896 selector decisions and 512 property requests")
    print("LIMIT: supplied event and reply results. No physical timing inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
