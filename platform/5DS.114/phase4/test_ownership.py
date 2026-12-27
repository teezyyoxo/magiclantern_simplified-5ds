# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Exercise producer identities, GUI forwarding and CtrlSrv completion."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE
import test_post as post
from test_cancel_controller import BEGIN, EXECUTE, FREE, INFO, LOG, PIXELS, QUEUE, RECV, REQUEST, WIN
from test_ownership_control import (GUI, RegisteredLink, TOKEN, bundle, expected_pixels, neutral,
                                    snapshot, stock, v)
from test_v10 import NEXT
import verify_v29

ORDERS = ("queued", "controller", "both", "reverse")


class Owned(RegisteredLink):
    def begin_test(self, pixels):
        self.start(pixels)
        self.base = self.s["lifecycle"]
        v.require(self.load(TOKEN+4) == self.s["observe_power"] and
                  self.load(self.base) == TOKEN and self.ids() == (1, 1, 0, 0),
                  "owner tracking did not start at registration")
        self.code.extend([(0xfe6e2c44, 0xfe6e2c86), *post.KERNEL[8:]])
        post.fixture(self, NEXT, self.q, None)
        self.messages = {}
        self.protect_pixels(UC_PROT_NONE)

    def ids(self):
        return tuple(self.load(self.base+i) for i in (4, 8, 12, 16))

    def dispatch_stop(self, address, number):
        depth = self.load(GUI+12)

        def receive(q, dst, timeout):
            self.store(dst, address)
            return 0

        def enqueue(prop, zero, obj, size):
            v.require(self.base+20 <= obj < self.base+20+32*12 and
                      (obj-self.base-20) % 12 == 0 and self.load(obj) == self.s["stop_reply"] and
                      self.load(obj+4) == number and self.load(obj+8) == self.load(0x1c31c),
                      "lost callback identity")
            self.messages[number] = prop, zero, obj
            return 0

        release = [] if self.releases else [(FREE, (WIN,), 0)]
        forward = [] if number is None else [
            (LOG, (0x84, 1), 0), (0xfe513238, (0x1000014e, 0, None, 3), enqueue)]
        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive), *release, *forward]))
        v.require(self.load(GUI+12) == depth-1 and self.releases == 1 and not self.fifo and
                  not self.load(WIN) and self.ring() == self.frozen and not self.handoffs,
                  "unexpected early completion or duplicate release")

    def reply(self, number, live):
        self.delivered = self.messages.pop(number)
        obj = self.delivered[2]
        v.require(self.load(obj+4) == number, "unreturned controller object reused")
        service = (0xfe480740, (0,), 0)
        self.route_controller([service, (LOG, (0x83, 3), 0), service, *(self.notify(0) if live else [])])
        v.require(not self.load(obj+4) and not post.depth(self, NEXT) and not self.handoffs,
                  "controller did not release the identity or dispatch hold")

    def reissue_normal(self, owner, first, new):
        self.prepare_refresh()
        self.trailer = new
        self.input(0, [BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                       *self.create(owner), *self.producer()], first)
        v.require(self.load(owner+32) == 0x8000 and not self.fifo and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  self.first != self.event_ptr, "new request did not wait")

    def exercise(self, order, reuse, cancel, new):
        first = self.trailer
        self.first = self.event_ptr
        if order != "queued":
            self.dispatch_stop(self.first, 1)
        self.begin_cancel(cancel, False)
        v.require(self.ids()[1] == 0, "cancellation did not revoke the subscription")
        owner = REQUEST if reuse else EXECUTE
        self.reissue_normal(owner, first, new)
        if order == "queued":
            self.dispatch_stop(self.first, None)
        if order == "controller":
            self.reply(1, False)
        v.require(self.ids() == (2, 2, 1, 0) and self.load(owner+32) == 0x8000 and
                  not self.fifo and self.load(GUI+12) == 1, "replacement advanced too soon")
        self.dispatch_stop(self.event_ptr, 2)
        if order == "both":
            self.reply(1, False)
        v.require(self.load(owner+32) == 0x8000 and not self.fifo and self.ids() == (2, 2, 2, 0),
                  "replacement advanced before own callback")
        self.reply(2, True)
        if order == "reverse":
            self.reply(1, False)
        v.require(not self.messages and self.ids() == (2, 0, 2, 0) and
                  not self.load(owner+32) and list(self.fifo) == [0] and
                  not self.load(GUI+12) and self.releases == 1 and self.serial_frames == 3 and
                  not self.handoffs and not self.writes, "missing or duplicate replacement completion")


def main(out, rom, dest=None, *, profile=verify_v29):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for order, reuse, thumb, busy, first, cancel, new in product(
            ORDERS, (True, False), (False, True), (True, False), (0, 1), (0, 1), (0, 1)):
        if dest and (thumb or not busy or first or not cancel or new):
            continue
        r = Owned(data, packets, thumb, first, busy)
        r.begin_test(pixels)
        r.exercise(order, reuse, cancel, new)
        name = order + ("-reuse" if reuse else "-fresh")
        if dest:
            snapshot(r, pixels, dest, "owner-"+name, profile.TAG)
        print("PASS: ownership", name, "thumb" if thumb else "arm", busy, first, cancel, new)
    print("LIMIT: serial edges, service calls and task arrivals are scheduled by the test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
