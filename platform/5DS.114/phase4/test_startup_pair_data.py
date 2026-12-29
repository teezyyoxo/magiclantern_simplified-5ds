# SPDX-License-Identifier: GPL-2.0-or-later
"""V59. Observe the relative two-sector check with media updates disabled."""
from pathlib import Path
import sys

from unicorn import UC_MEM_READ, UC_MEM_WRITE

from test_startup_consumer import (ALIAS, ALIGNED, DEVICE, REGS, Consumer, Measured, bundle,
                                   stock, v, verify_v33)

PAIR = [(0xfe2bf01a, 0xfe2bf174), (0xfe2bf1ac, 0xfe2bf276), (0xfe59678c, 0xfe5967b0),
        (0xfe3f4528, 0xfe3f452c), (0x8000ac54, 0x8000ac90), (0x8000ae3c, 0x8000ae88)]


def image(word, field=0):
    data = bytearray(1024)
    data[17:19] = field.to_bytes(2, "little")
    data[1000:1004] = word.to_bytes(4, "little")
    return bytes(data)


VALUE = 6789
# First attempt, bytes replaced on retry, lookup result, expected RAM edit.
CASES = {
    "complete": (image(1234), image(VALUE), 0, False),
    "half": (image(1234), image(VALUE)[:512], 0, True),
    "blank": (bytes(1024), b"", 0, True),
    "field": (image(1234), image(VALUE, 1)[:512], 0, False),
    "lookup": (image(1234), b"", 1, False),
}


class Pair(Consumer):
    length = 1024
    consumer_pc = 0xfe2bf1ad

    def prepare(self):
        first, retry, result, self.edit = CASES[self.label]
        self.payloads = (first, retry)
        self.retry_ready = None
        self.store(DEVICE+0x64, 24)
        self.supplied[0xfe2680cc] = ((0,), 0)
        self.supplied[0xfe2684a8] = ((0, None), self.lookup)
        self.lookups, self.compared, self.gates = [], [], []

    def lookup(self, drive, ptr):
        self.lookups.append(drive)
        self.store(ptr, VALUE)
        return CASES[self.label][2]

    def consume(self):
        with self.allow(*PAIR):
            super().consume()

    def step(self, cpu, pc, size, data):
        if self.tracking:
            v.require(pc not in (0xfe2bf254, 0xfe2befea), "unexpected media operation")
            if pc == 0xfe2bf21e:
                self.compared.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[3])))
            if pc == 0xfe2bf248:
                self.gates.append(self.load(DEVICE+0x38))
        super().step(cpu, pc, size, data)

    def verify_consumer(self):
        v.require(self.lookups == [0] and self.prepared == [(24, 2, 32)]*2 and self.status ==
                  int(self.label == "lookup") and not self.load(DEVICE+0x38), "lookup result")
        first, retry = self.payloads
        expected = bytearray(retry+first[len(retry):])
        before = int.from_bytes(expected[1000:1004], "little")
        compared = [] if self.label in ("lookup", "field") else [(before, VALUE)]
        v.require(self.compared == compared and self.gates == ([0] if self.edit else []),
                  "last word comparison")
        reads = set()
        writes = []
        for attempt, access, offset, size in self.accesses:
            v.require(attempt == 2 and 0 <= offset <= self.length-size, "two-sector alias")
            if access == UC_MEM_READ:
                reads.update(range(offset, offset+size))
            else:
                v.require(access == UC_MEM_WRITE, "sector access")
                writes.append((offset, size))
        if self.edit:
            expected[1000:1004] = VALUE.to_bytes(4, "little")
        v.require(writes == ([(n, 1) for n in range(1000, 1004)] if self.edit else [])
                  and self.cpu.mem_read(ALIAS, self.length) == expected
                  and self.cpu.mem_read(ALIGNED, self.length) == bytes([0x7e])*self.length,
                  "RAM changes")
        second = set(range(512, 1024))
        v.require(reads & second == (set() if self.label == "field" else second),
                  "second sector copy")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name in CASES:
        class Probe(Pair):
            label = name

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
            else:
                raise AssertionError("missing consumer")
        print("PASS:", name, "2 starts, count", r.counts, "status", r.status,
              "comparison", r.compared, "RAM edit", r.edit)
    v.require(runs == 10, "consumer coverage")
    print("PASS: 10 two-sector starts, 20 transfers and 320 cache line operations")
    print("LIMIT: supplied services, timing and DMA data. Media updates disabled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
