# SPDX-License-Identifier: GPL-2.0-or-later
"""V57. Follow exact counts, partial counts and zero through read consumers."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_sector_recovery import (BUFFER, DEVICE, ENTRY, FLAGS, LOG, NATIVE, READER,
                                          REGS, Media, Replay, bundle, expected_pixels,
                                          stock, v, verify_v33)

# Only read-side entries. Stop the one- and two-sector paths before any
# successful-buffer parsing. The allocator supplies an opaque buffer token.
CONSUMERS = [(0xfe2bf1ac, 0xfe2bf1f4), (0xfe2bf25c, 0xfe2bf2be),
             (0xfe2bf2d8, 0xfe2bf2e4), (0xfe51660e, 0xfe516666), (0xfe51666a, 0xfe51669c),
             (0xfe2f1c08, 0xfe2f1c2a), (0xfe2f1c70, 0xfe2f1cb8), (0xfe2f1f86, 0xfe2f1f8c)]
# Entry, arguments, number of successful rows before failure (None for
# uninterrupted success), sector counts seen at the comparison, outer result.
CASES = {
    "exact": (READER, (DEVICE, BUFFER, 257, 12), None, [257], 0),
    "partial": (READER, (DEVICE, BUFFER, 257, 12), 1, [256], 1),
    "first": (0xfe2bf277, (DEVICE, 0), 0, [0], 1),
    "pair": (0xfe2bf1ad, (DEVICE, 0), 0, [0], 1),
    "loop": (0xfe516699, (), 1, [256], 0),
    "advance": (0xfe516699, (), 17, [4096, 256], 0),
    "direct": (0xfe2f1c09, (DEVICE+12, 0x1002), 0, [], 0),
}


class Counts(Media):
    def step(self, cpu, pc, size, data):
        if self.tracing_media:
            if pc == ENTRY-1:
                self.requests_seen.append(tuple(cpu.reg_read(reg) for reg in REGS))
            if pc == 0xfe2bf18c:
                self.compared.append(cpu.reg_read(REGS[0]))
            if pc == LOG and (cpu.reg_read(UC_ARM_REG_LR) & ~1) == 0xfe2f1cb6:
                self.printed.append(cpu.reg_read(REGS[3]))
            if pc in (0xfe2bf19a, 0xfe2bf19e):
                self.status_seen.append(int(pc == 0xfe2bf19a))
            if pc in (0xfe3f43f0, 0xfe3f44c8, 0xfe52a432, 0xfe52a47e, 0xfe465788):
                arg = cpu.reg_read(REGS[0]) if pc in (0xfe3f43f0, 0xfe3f44c8) else None
                self.cleanup.append((pc, arg))
                self.pending.append((pc, (), BUFFER if pc == 0xfe3f43f0 else 0))
            elif pc in (0xfe2680cc, 0xfe2befd0, 0xfe28f118):
                self.pending.append((pc, (0,), DEVICE if pc == 0xfe2befd0 else 0))
        super().step(cpu, pc, size, data)

    def run_case(self):
        entry, args, ok, expected, final = CASES[self.case]
        self.requests_seen, self.compared, self.status_seen, self.printed = [], [], [], []
        self.cleanup = []
        self.profile = "absent"
        self.outcomes = [0, 0] if ok is None else [0]*ok + [1]*6
        self.code = [*NATIVE, *CONSUMERS]
        self.store(DEVICE+0x28, 512)
        self.store(DEVICE+0x60, 0x90000)
        self.store(DEVICE+0x64, 24)
        self.store(DEVICE+0x84, 7)
        self.store(0x13444, 0)
        Replay.call(self, entry, args, final, limit=30000)
        offsets, cleanup = [(12, 257)], []
        alloc, free = 0xfe3f43f0, (0xfe3f44c8, BUFFER)
        if self.case in ("loop", "advance"):
            offsets = [(0x20000+24+4096*i, 4096) for i in range(len(expected))]
            cleanup = [(alloc, 0x200000), (0xfe52a432, None)]
            if len(expected) == 2:
                cleanup.append((0xfe465788, None))
            cleanup.extend([(0xfe52a47e, None), free])
        elif self.case == "first":
            offsets, cleanup = [(0, 1)], [(alloc, 512), free]
        elif self.case == "pair":
            offsets, cleanup = [(24, 2)], [(alloc, 1024), free]
        elif self.case == "direct":
            offsets, cleanup = [(7, 1)], [(alloc, 512)]
            v.require(self.load(0x13444) == BUFFER, "retained buffer")
        status = [int(count != n) for count, (_, n) in zip(expected, offsets)]
        v.require(self.requests_seen == [(DEVICE, BUFFER, start, n) for start, n in offsets]
                  and not self.outcomes and self.load(DEVICE+0x54) == int(ok is not None),
                  "read offsets and completion")
        v.require(self.compared == expected and self.status_seen == status
                  and self.printed == ([0] if self.case == "direct" else []), "count conversion")
        v.require(self.cleanup == cleanup, "consumer cleanup")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = reads = comparisons = 0
    for label in CASES:
        class Probe(Counts):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            runs += 1
            reads += len(r.requests_seen)
            comparisons += len(r.compared)
        print("PASS:", label, "16 starts, compared", r.compared, "status", r.status_seen,
              "logged directly", r.printed, "outer result", CASES[label][-1])
    v.require((runs, reads, comparisons) == (112, 128, 112), "consumer coverage")
    print("PASS: 112 verified menus, 128 sector calls, 112 count comparisons")
    print("LIMIT: supplied handles, row outcomes, register data, allocation and ancillary services.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
