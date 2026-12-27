# SPDX-License-Identifier: GPL-2.0-or-later
"""V26. Replay normal shutdown delivery from the stock two-byte receiver."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from test_manager_order import (GUI, HALF, HANDLERS, LOCK, LOG, Manager, PM, SCHEDULES,
                                SHUTDOWN, bundle, expected_pixels, neutral, snapshot, stock, v, words)
from test_power_bridge import COPY
from test_v10 import RW
from test_v13 import PM_TASK, STAGE
import verify_v26

RX, BUFFERS, MIRROR, LISTENER = 0xa290, 0x30644, 0x30244, 0x50b4
RECORDS, PAYLOADS = 0x3180000, 0x3181000
SLOTS = 80


class Receiver(Manager):
    trailer = 1

    def initialize_listener(self, rom):
        self.store(LISTENER, self.load(0xfe54b9b4))

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.code += [(0xfe323dee, 0xfe323e5a), (0xfe54b552, 0xfe54b560),
                      (0xfe54b5cc, 0xfe54b5d0), (0xfe54b5fa, 0xfe54b5fe),
                      (0xfe54b60e, 0xfe54b618), (0xfe54b624, 0xfe54b63e),
                      (0xfe54b804, 0xfe54b818), (0xfe465d3e, 0xfe465de0),
                      (0xfe465b5a, 0xfe465b5e)]
        # Model the startup task and pool allocations. Preserve the actual
        # callback registration and let stock code write every descriptor.
        self.cpu.mem_map(RECORDS, 0x6000, RW)
        self.store(PM+16, RECORDS)
        self.store(PM+20, self.initial)
        self.store(RX+4, self.rx_initial)
        self.store(RX+40, self.load(0xfe54b940))
        self.initialize_listener(rom)
        self.call(0xfe54b805, (0xfe465d3f, 0), None)
        v.require(self.load(LISTENER) == 0xfe465d3f and self.load(RX+40) == 0xfe54b553
                  and not self.load(RX+8) and not self.load(PM+24), "receiver setup")
        for i in range(SLOTS):
            self.store(BUFFERS+4*i, PAYLOADS+256*i)
        self.queued = deque()
        self.posts = []

    def receive_word(self, word, more, steps):
        self.call(0xfe323def, (word,), int(more), *steps)

    def offer(self, value):
        # Three normal two-byte input samples. Their arrival and the final
        # acknowledgement flag reproduce the V25 assumption about the peer.
        message = bytes((6, 5, 2, self.channel, value, self.trailer))
        i = len(self.posts)
        slot, rx = (self.initial+i) % SLOTS, (self.rx_initial+i) % SLOTS
        record, data = RECORDS+20*slot, PAYLOADS+256*rx
        before = len(self.queued)
        active = self.load(PM+28), self.load(self.record+12)
        v.require(self.load(RX+4) == rx and self.load(PM+20) == slot and
                  self.load(PM+24) == before, "wrong queue indices")

        def post(task, manager, kind, addr, size):
            v.require(self.cpu.mem_read(addr, 20) == words(2, self.channel, data+8, 2, self.trailer)
                      and self.cpu.mem_read(data+4, 6) == message
                      and self.cpu.mem_read(MIRROR, 6) == message, "unexpected record or input")
            self.posts.append((value, active))
            self.queued.append((value, addr))
            return 0

        for j in (0, 2, 4):
            steps = []
            if j == 0:
                steps = [(0xfe52a4cc, (3,), 0)]
            if j == 4:
                steps = [(COPY, (MIRROR, data+4, 6), self.copy),
                         (STAGE, (PM_TASK, PM, 10, record, 20), post),
                         (0xfe52a552, (3,), 0)]
            self.receive_word(int.from_bytes(message[j:j+2], "little"), j != 4, steps)
            v.require(self.load(RX+8) == (j+2) % 6 and
                      self.load(PM+24) == before+int(j == 4) == len(self.queued),
                      "early, missing or duplicate receive")
        v.require(self.load(RX+4) == (rx+1) % SLOTS and self.load(PM+20) == (slot+1) % SLOTS
                  and active == (self.load(PM+28), self.load(self.record+12)),
                  "unexpected index or implicit completion")

    def receive(self, value, steps, busy):
        if not self.queued:
            self.offer(value)
        expected, addr = self.queued.popleft()
        v.require(value == expected, "receive order")
        prefix = [(LOG, (0, 6, None, 0x97c), 0), (LOG, (0, 22, None, SHUTDOWN), 0)] if busy else [
            (0xfe52a4cc, (1,), 0)]
        if not self.trailer:
            prefix = []
        # The manager can already be tracking the same property when a
        # subsequent input arrives without requesting its own completion.
        tracked = busy or bool(self.trailer)
        self.handler = 10
        count = len(self.routes)
        outstanding = self.load(self.record+12)
        v.require(bool(outstanding) == busy, "unexpected subscriber count before receive")
        counted = [(LOG, (0, 3, None, SHUTDOWN), 0)] if tracked else []
        self.call(self.load(HANDLERS+80), (PM, addr), self.load(0xa2c8), *prefix, *steps,
                  *counted, *LOCK, limit=5000)
        v.require(self.routes[count:] == [(10, SHUTDOWN, value)] and
                  self.load(PM+24) == len(self.queued) and self.load(PM+28) == (SHUTDOWN if tracked else 0xffffffff) and
                  self.load(self.record+12) == outstanding+int(tracked), "wrong delivery")

    def incoming(self, value, steps):
        v.require(self.load(PM+28) == 0xffffffff and not self.acks, "expected idle manager")
        self.receive(value, steps, False)

    def overlap(self, value, steps):
        self.outstanding(1)
        self.receive(value, steps, True)


# Either ring can wrap independently of the other one.
STARTS = ((0, 0), (79, 0), (0, 79), (78, 79))
CASES = ("serial", "lost", "pending", "cancel", "replace", "in-flight")


def main(out, rom, dest=None, *, profile=verify_v26):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, point, start, case in product((False, True), (0, HALF, 2*HALF-1), STARTS, CASES):
        if dest and (thumb or point != HALF or start != STARTS[-1]):
            continue
        r = Receiver(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial = start
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], point, 2, True, False
        r.start(pixels)
        r.observe(pixels, case)
        idle, active = (0xffffffff, 0), (SHUTDOWN, 1)
        events = [(0, idle)]
        if case in ("serial", "lost"):
            events.extend((n, idle) for n in (4, 0, 3))
        elif case != "pending":
            events.append((4, active))
            if case != "cancel":
                events.append((0, active))
        v.require(r.posts == events and not r.queued and not r.load(PM+24),
                  "queue order or active state changed")
        if dest:
            snapshot(r, pixels, dest, "receiver-"+case, profile.TAG)
        print("OBSERVED: receiver", case, "thumb" if thumb else "arm", point, start,
              "posts", len(r.posts), "GUI", r.load(GUI+12), "commands", len(r.handoffs))
    print("LIMIT: input samples, task scheduling, peer and physical switch remain modeled.")
    print("LIMIT: only a separate execute leads to submission. Lost TX still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
