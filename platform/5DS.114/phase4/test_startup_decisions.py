# SPDX-License-Identifier: GPL-2.0-or-later
"""V56. Execute the sector caller from entry through retries and partial return."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_defaults import PNG, neutral, snapshot
from test_startup_fpga import (FLAGS, LOG, Sequence, bundle, expected_pixels, stock,
                               v, verify_v33)

CONTEXT, BUFFER, LOCK = 0x22a00, 0x400000, 0x319
ENTRY, ROW, SHORT = 0xfe2f164d, 0xfe3def4c, 0xfe3de25e
RECOVER, POLL = 0xfe2f15f0, 0xfe2bfc0e
CODE = [(0xfe2f158a, 0xfe2f158e), (0xfe2f164c, 0xfe2f16a8), (0xfe2f18c4, 0xfe2f1a22)]
# Mode, requested sectors, attempt results (None means poll failure),
# recovery return, expected completed sectors, attempt numbers after which to recover.
CASES = {
    "clean": (4, 1, (0,), 0, 1, ()),
    "retry": (5, 1, (1, 1, 0), 0, 1, ()),
    "recover": (6, 1, (1, 1, 1, 0), 0, 1, (3,)),
    "exhausted": (4, 1, (1,)*6, 0, 0, (3,)),
    "partial": (5, 257, (0,)+(1,)*6, 0, 256, (4,)),
    "carry": (4, 257, (1, 1, 0, 1, 0), 0, 257, (4,)),
    "poll": (6, 1, (None, 1, None, 0), 1, 1, (3,)),
    "even": (6, 257, (2,), 0, 257, ()),
}
CAPTURES = ("clean", "retry", "recover", "partial")


class Decisions(Sequence):
    checking = False

    def step(self, cpu, pc, size, data):
        if not self.checking:
            return super().step(cpu, pc, size, data)
        args = tuple(cpu.reg_read(reg) for reg in REGS)
        if pc == LOG:
            self.pending.append((pc, (), 0))
        elif pc == POLL:
            self.attempt += 1
            v.require(self.attempt <= len(self.results), "extra attempt")
            self.pending.append((pc, (0, 100), -1 if self.results[self.attempt-1] is None else 0))
        elif pc == ROW:
            self.requests.append(args)
            result = self.results[self.attempt-1]
            v.require(result is not None, "transfer after failed poll")
            self.pending.append((pc, (), result))
        elif pc == RECOVER:
            self.recovery.append(self.attempt)
            self.pending.append((pc, (CONTEXT,), self.recovery_result))
        elif pc in (0xfe2f0e5a, 0xfe2f0f20):
            self.prepared.append((pc, *args[:3]))
            self.pending.append((pc, (), 0))
        elif pc == SHORT:
            self.shorts.append(args[:3])
            self.pending.append((pc, (), 0))
        elif pc in (0xfe2bfb40, 0xfe2bfb5c):
            self.row_gates.append(pc)
            self.pending.append((pc, (0,), 0))
        elif pc in (0xfe3f44e0, 0xfe3f4480):
            self.locks.append(pc)
            self.pending.append((pc, (LOCK, 2000) if pc == 0xfe3f44e0 else (LOCK,), 0))
        Replay.step(self, cpu, pc, size, data)

    def sequence(self):
        label = self.profile_name
        self.profile_name = "ready"
        super().sequence()
        mode, count, self.results, self.recovery_result, completed, recoveries = CASES[label]
        cpu = self.cpu
        saved, code = cpu.context_save(), self.code
        scratch = bytes(cpu.mem_read(CONTEXT, 192))
        self.shorts, self.requests, self.prepared, self.recovery = [], [], [], []
        self.row_gates, self.locks = [], []
        self.attempt = 0
        try:
            self.code = CODE
            self.checking = True
            # Reuse the isolated fixture's scratch page. The synthetic
            # sector buffer is only an argument. No media backend exists.
            cpu.mem_write(CONTEXT, bytes(192))
            self.store(CONTEXT+0x48, LOCK)
            self.store(CONTEXT+0x90, int(mode != 4))
            self.store(CONTEXT+0x94, int(mode == 6))
            args = (CONTEXT, BUFFER, 12, count)
            Replay.call(self, ENTRY, args, completed, limit=20000)
            failed = completed < count
            v.require(self.load(CONTEXT+0x54) == failed and self.attempt == len(self.results)
                      and tuple(self.recovery) == recoveries, "retry decision")
            self.check_progress(mode, count, completed)
            if failed:
                # A new call with this device state must return zero before
                # acquiring the lock or attempting the uncompleted sector.
                before = (self.attempt, len(self.requests), len(self.shorts), len(self.locks))
                Replay.call(self, ENTRY, (CONTEXT, BUFFER, 12+completed, 1), 0)
                v.require(self.load(CONTEXT+0x54) == 1 and before ==
                          (self.attempt, len(self.requests), len(self.shorts), len(self.locks)),
                          "failure latch")
        finally:
            cpu.mem_write(CONTEXT, scratch)
            self.checking = False
            self.code = code
            cpu.context_restore(saved)

    def check_progress(self, mode, count, completed):
        requests, prepared, shorts = [], [], []
        offset = 0
        for result in self.results:
            shorts.extend([(0xfe74bdcc, 7, 0), (0xfe74bde0, 7, 0)])
            if result is None:
                continue
            length = min(count-offset, 0xf000 if mode == 6 else 256)
            prepared.append((0xfe2f0e5a if mode == 6 else 0xfe2f0f20, 12+offset, length,
                             {4: 0x20, 5: 0xc8, 6: 0x25}[mode]))
            requests.append((BUFFER+512*offset, 512, length, mode))
            if not result & 1:
                shorts.extend([(0xfe74bfac, 7, 0), (0xfe74bde0, 7, 0)])
                offset += length
        v.require(offset == completed and self.requests == requests and self.prepared == prepared
                  and self.shorts == shorts and self.row_gates == [0xfe2bfb40, 0xfe2bfb5c]*len(requests)
                  and self.locks == [0xfe3f44e0, 0xfe3f4480], "sector progress")


def check_frames(dest):
    names = {f"v56-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V56 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = attempts = requests = recoveries = 0
    for label in CASES:
        class Probe(Decisions):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            attempts += r.attempt
            requests += len(r.requests)
            recoveries += len(r.recovery)
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v56")
        print("PASS:", label, "16 starts, attempts", r.attempt, "rows", len(r.requests),
              "recovery after", r.recovery, "sectors returned", CASES[label][4])
    v.require((menus, attempts, requests, recoveries) == (128, 496, 464, 80), "sector coverage")
    if dest:
        check_frames(dest)
    print("PASS: 128 verified menus, 496 attempts, 464 row requests and 80 recovery calls")
    print("LIMIT: supplied device state, lock, status, row and recovery results. No media access.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
