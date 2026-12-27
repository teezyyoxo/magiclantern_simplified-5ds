# SPDX-License-Identifier: GPL-2.0-or-later
"""V28. Run the registered request and serial handlers against synthetic pins."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE

from test_receiver import RX
from test_receiver_reply import BUFFERS, SIGNAL, TX_TABLE
from test_sender_cancel import (GUI, HALF, Mixed, SCHEDULES, bundle, expected_pixels, neutral,
                                snapshot, stock, v)
from test_v10 import RW
import verify_v28

SIO = 0xc0820000
GO, BUSY, OUT, IN = (SIO+n for n in (0x304, 0x310, 0x318, 0x31c))
LEVEL, EDGE = SIGNAL+4, SIGNAL+8
MREQ, SIO3 = 0xfe323abd, 0xfe323b27


class Serial(Mixed):
    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        v.require((self.load(0xfe323d64), self.load(0xfe323d74)) == (MREQ, SIO3) and
                  self.cpu.mem_read(0xfe323d68, 8) == b"MREQ_ISR" and
                  self.cpu.mem_read(0xfe323d78, 8) == b"SIO3_ISR", "handler registration")
        self.code += [(0xfe32397c, 0xfe323bb4), (0xfe4c3f60, 0xfe4c3f6e)]
        self.cpu.mem_map(SIO, 4096, RW)
        self.store(RX+48, LEVEL)
        self.store(RX+52, EDGE)
        self.store(RX+16, self.start_slot)
        for n in range(5):
            self.store(TX_TABLE+4*(50+n), BUFFERS+256*(50+n))
        self.ops = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.observe, begin=SIO, end=SIO+4095)
        self.serial_frames = 0

    def observe(self, cpu, access, addr, size, value, unused):
        v.require(size == 4 and addr in (BUSY, OUT, GO), "unexpected serial write")
        self.ops.append((addr, value))

    def link_edge(self, high, busy=False):
        self.store(LEVEL, int(high) << 16)
        self.store(BUSY, int(busy))
        self.ops.clear()
        self.call(MREQ, (), None)
        v.require(self.load(RX+24) == int(busy) and
                  self.ops == ([(OUT, 0), (GO, 1)] if high and not busy else []),
                  "unexpected request or deferred transfer")

    def receive_word(self, word, more, steps):
        # The simulated link supplies one completion for each requested clock.
        # An optional new request arrives during the previous final word.
        if not self.load(RX+8) and (not self.serial_frames or not self.defer_edge):
            if not self.serial_frames:
                self.link_edge(False)  # Inactive level with both TX rings empty.
            self.link_edge(True)
        v.require(self.ops == [(OUT, 0), (GO, 1)], "unsolicited serial completion")
        pending = not more and self.defer_edge and self.serial_frames < 2
        if pending:
            self.store(LEVEL, 0)
            self.link_edge(True, True)
        self.store(GO, 0)
        self.store(IN, int.from_bytes(word.to_bytes(2, "little"), "big"))
        self.ops.clear()
        self.call(SIO3, (), None, *steps)
        start = [(OUT, 0), (GO, 1)] if more or pending else []
        v.require(self.ops == [(BUSY, 0), *start] and not self.load(RX+24),
                  "unexpected continuation or retained request")
        if not more and not pending:
            self.store(LEVEL, 0)
        self.ops = self.ops[1:]
        self.serial_frames += int(not more)


def main(out, rom, dest=None, *, profile=verify_v28):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, delivered, flag, defer in product((False, True), repeat=5):
        if dest and (thumb or not busy or delivered):
            continue
        r = Serial(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial, r.start_slot, r.trailer = 78, 79, 49, int(flag)
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
        r.defer_edge = defer
        r.start(pixels)
        r.compare(pixels, int(flag), int(flag), delivered)
        v.require(r.serial_frames == 3 and [p[0] for p in r.posts] == [0, 4, 0] and
                  not r.ops and not r.notifications and r.load(GUI+12) == 1,
                  "wrong message sequence, local output or GUI depth")
        label = ("pending" if defer else "separate") + "-" + str(int(flag))
        if dest:
            snapshot(r, pixels, dest, "link-"+label, profile.TAG)
        print("OBSERVED: serial", label, "thumb" if thumb else "arm", busy, delivered,
              "three frames before local output, one GUI event left")
    print("LIMIT: request edges, clock completions, input words and dispatch times are supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
