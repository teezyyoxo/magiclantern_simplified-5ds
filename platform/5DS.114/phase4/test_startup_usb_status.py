# SPDX-License-Identifier: GPL-2.0-or-later
"""V65. Follow USB status reads and retry decisions after the verified menu."""
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from test_services import REGS
from test_startup_usb_dispatch import DRIVER
from test_startup_whole_report import (FLAGS, PNG, PROFILES, Publisher, Replay, bundle,
                                       expected_pixels, neutral, snapshot, stock, v, verify_v33)

PIN, ACCESS, READ, WRITE = 0xfe4c3f60, 0xfe4de264, 0xfe74bfe8, 0xfe74bffc
POLL, STATUS = 0xfe49b4c2, 0xfe49c6fa
NATIVE = [(POLL, 0xfe49b4e8), (STATUS, 0xfe49c8da)]
# Include a valid low half with a nonzero upper half, success on the
# last allowed attempt, exhaustion and a disabled input.
CASES = [(1,), (2,), (0x10001, 2), (0, 3, 0, 1), (3, 3, 3, 3), ()]


def services(replies):
    yield PIN, (0xd20b0028,), int(bool(replies))
    for word in replies:
        for mask, value in ((0x4000, 0x2000), (0x2000, 0x4000)):
            # One miss then a match at each poll. The other bit alone
            # cannot satisfy this wait.
            for flags in (value, mask):
                yield ACCESS, (READ, 24, 0), flags
            if mask == 0x4000:
                for index, arg in ((24, mask), (15, 5), (16, 0), (17, 0), (18, 0)):
                    yield ACCESS, (WRITE, index, arg), 0
            else:
                for index, arg in enumerate((word & 65535, word >> 16, 11, 22), 25):
                    yield ACCESS, (READ, index, 0), arg
                yield ACCESS, (WRITE, 24, mask), 0
    if replies and replies[-1] not in (1, 2):
        yield 0xfe3f4530, (0, 1), 0


class Status(Publisher):
    testing = False

    def step(self, cpu, pc, size, data):
        if self.testing:
            if pc == POLL:
                self.waits.append(tuple(cpu.reg_read(reg) for reg in REGS[:2]))
            return Replay.step(self, cpu, pc, size, data)
        super().step(cpu, pc, size, data)

    def check_sample(self, replies):
        waits = []
        for i in range(len(replies)):
            waits.extend([(0x4000, 10000), (0x2000, 100000 if i else 10000)])
        v.require(self.waits == waits, "poll masks and limits")
        value = replies[-1] if replies else 0
        state = (int(value == 2), value) if value in (1, 2) else (0, 7)
        v.require((self.load(DRIVER), self.load(DRIVER+28)) == state, "status and busy word")

    def exercise(self):
        if not any(lo <= DRIVER <= hi for lo, hi, _ in self.cpu.mem_regions()):
            self.cpu.mem_map(0xa000, 4096)
        saved = self.code
        self.code, self.testing = NATIVE, True
        self.store(DRIVER+68, 0)
        for replies in CASES:
            self.waits = []
            self.store(DRIVER, 0)
            self.store(DRIVER+28, 7)
            failed = int(bool(replies) and replies[-1] not in (1, 2))
            Replay.call(self, STATUS | 1, (), failed, *services(replies), limit=5000)
            self.check_sample(replies)
        self.code, self.testing = saved, False


def check_frames(dest):
    names = {f"v65-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V65 capture set")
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
        class Probe(Status):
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
                snapshot(r, pixels, dest, f"{heap}-{label}", "v65")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 384 status decisions and 1536 polling loops")
    print("LIMIT: supplied pin and register values. No physical USB timing inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
