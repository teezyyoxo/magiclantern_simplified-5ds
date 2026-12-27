# SPDX-License-Identifier: GPL-2.0-or-later
"""V28. Require actual serial output before offering the next modeled request."""
from itertools import product
from pathlib import Path
import sys

from test_cancel_controller import EXECUTE, REQUEST
from test_peer_link import (BUFFERS, BUSY, GO, GUI, HALF, IN, LEVEL, MREQ, OUT, RX, SCHEDULES,
                            SIO3, Serial, bundle, expected_pixels, neutral, snapshot, stock,
                            v, verify_v28)

# Full transfers including their length and final padding, in wire order.
CHANGE = bytes((6, 5, 2, 11, 2, 0))
ACK = bytes((8, 6, 0, 0, 2, 11, 0, 0))


class PeerWait(Serial):
    defer_edge = False

    def drain(self, expected):
        # Use a low request level and zero input. Do not deliver another
        # property during the outgoing transfer. Completion timing is modeled.
        count = len(self.posts)
        self.link_ready()
        self.call(MREQ, (), None, (0xfe52a4cc, (3,), 0))
        result = bytearray()
        for n in range(0, len(expected), 2):
            v.require(self.ops == [(OUT, self.load(OUT)), (GO, 1)] and
                      self.load(RX+20) == n+2, "missing serial output or clock")
            result.extend(self.load(OUT).to_bytes(2, "big"))
            self.link_ready()
            final = n+2 == len(expected)
            steps = [(0xfe52a552, (3,), 0)] if final else []
            self.call(SIO3, (), None, *steps)
            v.require(self.ops[:1] == [(BUSY, 0)], "serial completion not cleared")
            self.ops = self.ops[1:]
        v.require(result == expected and not self.ops and len(self.posts) == count and
                  self.load(RX+16) == (self.start_slot+1) % 50 and not self.load(RX+20) and
                  self.cpu.mem_read(BUFFERS+256*self.start_slot+2, 1) == b"\0" and
                  self.notifications == [0xc0003, 0xd0002], "unexpected transfer or retirement")
        self.link_edge(False)
        return bytes(result)

    def link_ready(self):
        self.store(LEVEL, 0)
        self.store(IN, 0)
        self.store(GO, 0)
        self.ops.clear()

    def wait_normal(self):
        first = self.trailer
        self.link_edge(False)
        self.check_tx([], gui_depth=1)
        self.first_reply()
        data = self.drain(ACK if first else CHANGE)
        self.trailer = 0
        self.incoming(4, self.cancel_steps())
        self.next_request(False)
        v.require(self.load(REQUEST+32) == 0x8000 and not self.fifo and
                  self.load(GUI+12) == 1 and self.serial_frames == 3, "replacement advanced")
        return data

    def wait_cancel(self, cancel, delivered):
        first = self.trailer
        self.begin_cancel(cancel, delivered)
        if first or not cancel:
            self.link_edge(False)
            v.require(self.serial_frames == 2 and not self.notifications and not self.fifo,
                      "unexpected cancellation output")
            return b""
        data = self.drain(ACK)
        self.trailer = 0
        self.replace(False)
        if not delivered:
            self.deliver_first()
        self.complete_first(EXECUTE)
        v.require(self.serial_frames == 3 and self.load(GUI+12) == 1 and
                  list(self.fifo) == [0], "wrong GUI notification owner")
        return data


def main(out, rom, dest=None, *, profile=verify_v28):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, first, slot in product((False, True), (False, True), (0, 1), (0, 49)):
        for cancel, delivered in [(None, False), *product((0, 1), (False, True))]:
            if dest and (thumb or not busy or not slot or delivered):
                continue
            r = PeerWait(data, packets, thumb, *SCHEDULES[0])
            r.initial, r.rx_initial, r.start_slot, r.trailer = 78, 79, slot, first
            r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
            r.start(pixels)
            if cancel is None:
                label = f"normal-{first}"
                sent = r.wait_normal()
            else:
                label = f"cancel-{first}{cancel}"
                sent = r.wait_cancel(cancel, delivered)
            v.require(not r.writes and not r.handoffs and not r.ops and not r.queued,
                      "unexpected final submission or residual traffic")
            if dest:
                snapshot(r, pixels, dest, "peer-"+label, profile.TAG)
            print("OBSERVED: peer wait", label, "thumb" if thumb else "arm", busy, slot,
                  delivered, sent.hex() or "silent", "frames", r.serial_frames)
    print("LIMIT: the test chooses when the peer waits. Register writes cannot prove delivery.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
