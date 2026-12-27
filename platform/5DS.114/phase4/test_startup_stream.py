# SPDX-License-Identifier: GPL-2.0-or-later
"""Pass the other four startup registration packets through the same manager."""
from itertools import product
from pathlib import Path
import sys

from test_power_inbox import ALLOC, FREE
from test_restored_dispatch import (MACHINE, ORDERS, PM, Routed, TABLE, TOKEN, bundle, expected_pixels,
                                    neutral, snapshot, stock, v, verify_v30)
from test_startup_services import PACKET
from test_v10 import RW

OTHER = 0x31c0000


class Stream(Routed):
    def unrelated(self, index, count, action):
        # Run the real dispatcher, registration header and node insertion.
        # Model the unrelated clients' token receivers and property lookups.
        packet = PACKET + 256*index
        token = OTHER + 512*index
        cpu = self.cpu
        header = bytes(cpu.mem_read(packet, 16))
        v.require(self.load(packet+12) == count and self.load(MACHINE+16) == action,
                  "wrong startup packet or selected table")
        calls = [(ALLOC, (12+12*count,), token), (self.load(packet+8) & ~1, (token,), 0)]
        def value(prop, ptr, size):
            self.store(ptr, OTHER + 0xb00)
            self.store(size, 4)
            return 0

        for i in range(count):
            key = self.load(packet+16+4*i)
            if key not in self.records:
                record = OTHER + 0x1000 + 64*len(self.records)
                self.store(record, key)
                self.store(record+28, record+28)
                self.store(record+32, record+28)
                self.records[key] = record, []
            record, nodes = self.records[key]
            nodes.insert(0, (token+12+12*i, token))
            calls.append((0xfe34d5e6, (key,), record))
            if key < 0x80000000:
                calls.extend([(0xfe34d592, (key,), key), (0xfe46a386, (key, None, None), value),
                              (self.load(packet) & ~1, (key, self.load(packet+4), OTHER+0xb00, 4), 0)])
        self.call(0x2339, (MACHINE, PM, 3, packet, 16+4*count), MACHINE,
                  *calls, (FREE, (packet,), 0), limit=10000)
        v.require(cpu.mem_read(token, 12) == header[12:] + header[:8]
                  and self.load(MACHINE+16) == action, "unrelated token or table changed")
        for record, nodes in self.records.values():
            ring = [record+28] + [node for node, owner in nodes]
            for i, node in enumerate(ring):
                v.require(self.load(node) == ring[(i+1) % len(ring)] and
                          self.load(node+4) == ring[i-1], "unrelated link lost")
            for node, owner in nodes:
                v.require(self.load(node+8) == owner, "unrelated token displaced")

    def install(self):
        if self.registered:
            return
        self.cpu.mem_map(OTHER, 0x2000, RW)
        self.records = {}
        lookup = (0xfe34d594, 0xfe34d6cc)
        self.code.remove(lookup)
        for index, count in enumerate((11, 37, 4)):
            self.unrelated(index, count, self.s["actions"])
            v.require(not self.load(0x4914) and not self.load(self.s["lifecycle"]),
                      "earlier startup message claimed ownership")
        self.code.append(lookup)
        self.timeline.clear()
        super().install()
        self.code.remove(lookup)
        self.unrelated(4, 1, TABLE)
        self.code.append(lookup)
        v.require(self.load(TOKEN+4) == self.s["observe_power"] and self.load(0x4914) == TOKEN,
                  "later registration displaced the power subscriber")


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for order, before, thumb, flag, busy in product(ORDERS, flags, flags, (0, 1), flags):
        if dest and (thumb or not flag or not busy or order != "reverse"):
            continue
        r = Stream(data, packets, thumb, flag, busy)
        r.dispatched = []
        if before:
            r.install()
        r.begin_test(pixels)
        r.exercise(order, True, flag, flag)
        v.require(r.dispatched == ([10, 10, 5, 10] if flag else [10, 10, 10]) and
                  r.load(MACHINE+16) == TABLE, "lost property delivery")
        point = "before" if before else "during"
        if dest:
            snapshot(r, pixels, dest, "stream-"+point, profile.TAG)
        print("PASS: five startup packets", order, point, thumb, flag, busy)
    print("LIMIT: simulated property lookups, values and callbacks for non-power clients.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
