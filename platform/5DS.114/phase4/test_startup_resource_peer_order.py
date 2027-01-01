# SPDX-License-Identifier: GPL-2.0-or-later
"""V751–760. Split a second resource packet across the first timer expiry."""
from pathlib import Path
import sys

from test_services import Replay
from test_startup_calculation import Calculation, WIRE, expected_pixels, sample, stock
from test_startup_request import ALLOC, DRIVER, HOLD, LINK, PEER, PORT, RECEIVE, RX, SerialStartup
from test_startup_resource_handoff import DATA, EVENT, MSG, OBJECT, Q, setup, words
from test_startup_resource_interval import COUNT, DEFER, GATE
from test_startup_worker import SLOT, WORKER
from test_usb_replay import bundle, run, v, verify_v33

INCOMING = 0xfe414ae9
READ = 0xfe414b1f
ORDERS = ("queued", "before", "held", "word1", "word2", "word3", "after", "silent")


def delivery(r, value, index):
    address = DATA+900
    envelope = MSG+16*index
    r.store(address, value)
    Replay.call(r, INCOMING, (address,), None, (0xfe3f44c8, (address,), 0),
                (0x10ea, (16,), envelope))
    Replay.call(r, READ, (), value & 15)
    v.require(r.load(DATA+4*index) == envelope and r.load(Q+16) >> 16 == index+1
              and r.cpu.mem_read(envelope, 16) == words(OBJECT, EVENT, 0, 0),
              "queue holds an event, count is shared")


def exercise(r):
    setup(r, False)
    r.code.append((INCOMING-1, 0xfe414b38))
    r.store(SLOT, OBJECT)
    for index, value in enumerate((0x36, 0x45, 0x45)):
        delivery(r, value, index)


class Arrival(Calculation):
    mode = "normal"

    def packet(self, index, start=0):
        value = (0x36, 0x45)[index]
        self.receive_words(self.samples[index], value, self.posted, None, range(start, 4))
        self.samples_seen.append(value)
        self.events_in.append(EVENT)
        self.posted += 1
        self.words_in += 4

    def prefix(self, index, length):
        self.store(PEER-4, PEER-16)
        self.store(PEER, 0xffffffff)
        with self.allow(*RECEIVE), self.ticking():
            for i in range(length):
                self.store(PORT+0x48, self.samples[index][i])
                calls = ([HOLD], [(ALLOC, (4,), PEER), DRIVER], [])[i]
                SerialStartup.irq(self, RX, DRIVER, DRIVER, *calls, interrupted=None)
                v.require(self.replies == 1 and not self.depth() and self.load(SLOT+28) == 6
                          and self.load(LINK+36) == int(i == 2), "no partial publication")

    def advance_ticks(self, count):
        with self.ticking():
            for _ in range(count):
                self.pulse()

    def client(self):
        self.process()
        self.packet(0)
        order, index = self.ordering, self.index
        if order == "queued":
            self.packet(index)
        self.process()
        if order == "silent":
            self.advance_ticks(33)
            return
        self.advance_ticks(10)
        length = int(order[-1]) if order.startswith("word") else 0
        if length:
            self.prefix(index, length)
        if order in ("before", "held"):
            self.packet(index)
        deferred = order in ("queued", "before")
        if deferred:
            self.process()
            self.events_in.append(EVENT)
        v.require(self.load(DEFER) == int(deferred), "repeat selected by worker")
        with self.allow(*WORKER), self.ticking():
            self.pulse(*([self.allocation()] if deferred else []))
        v.require(self.load(GATE) and self.depth() == int(deferred or order == "held")
                  and self.expiries == [110], "expiry and queued ownership")
        if not self.depth():
            self.packet(index, length)
        self.process()
        self.expire(False)

    def revisit(self):
        self.verify_transport()
        latest = (6, 5)[self.index]
        silent = self.ordering == "silent"
        expected = [latest if self.ordering == "queued" else 6]
        if not silent:
            expected.append(latest)
        v.require(self.reads == expected and self.replies == len(expected) and not self.depth()
                  and self.posts == [1] and not self.load(COUNT) and self.transmit == WIRE
                  and self.expiries == ([110] if silent else [110, 220])
                  and self.visits == self.posted == 1+len(expected)+int(self.ordering in ("before", "queued")),
                  "worker readings, replies and no autonomous retry")


def sweep(data):
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    frames = sample(data, packets, pixels)
    for i, order in enumerate(ORDERS):
        for index in ((0,) if order == "silent" else (0, 1)):
            for pool in (False, True):
                class Probe(Arrival):
                    samples, ordering = frames, order

                Probe.index = index
                r = Probe(data, packets, bool(i%2), pool, bool(index), 14, "first")
                r.finish_start(pixels)
                print("PASS: timing", order, index, pool, *r.reads, "visits", r.visits)


if __name__ == "__main__":
    run("v760", exercise, [], "64 shared-count checks after three received notifications")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33))
