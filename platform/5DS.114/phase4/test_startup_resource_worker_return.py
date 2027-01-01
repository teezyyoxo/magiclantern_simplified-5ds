# SPDX-License-Identifier: GPL-2.0-or-later
"""V721–730. Replay notification bursts and readiness across the deferred visit."""
from pathlib import Path
import sys

from test_startup_calculation import (COMPLETE, Calculation, EVENT, FIELD, OBJECT, SEQ, SIGNAL,
                                      STORAGE, WIRE, expected_pixels, sample, stock)
from test_startup_resource_handoff import blocked
from test_startup_resource_interval import COUNT, DEFER, GATE, HANDLE
from test_startup_worker import ACTIVE, CLOCK, MSG, WORKER, words
from test_usb_replay import bundle, run, v, verify_v33

READY = OBJECT+0x144
PROFILES = ("before", "queued", "late", "done")


class Burst(Calculation):
    mode = "waiting"
    offset = 0
    repeats = 1
    profile = "before"

    def prepare(self, first_side, second_side):
        calls, expected = super().prepare(first_side, second_side)
        if self.visits > 1 and not self.load(READY) and self.load(GATE) and self.load(FIELD):
            for call in SIGNAL:
                calls.remove(call)
        return calls, expected

    def advance_ticks(self, ticks):
        with self.ticking():
            for _ in range(ticks):
                self.pulse()

    def client(self):
        self.process()  # initialization event 28
        done = self.profile == "done"
        if done:
            self.mode = "normal"
            self.store(READY, 1)
        self.notify_count(0)
        handle = self.load(HANDLE)
        v.require(self.posts == ([1] if done else []) and self.load(COUNT) == 1
                  and self.load(FIELD) == (0 if done else COMPLETE), "first calculation")
        self.advance_ticks(self.offset)
        self.store(STORAGE+12, 48)
        for _ in range(self.repeats):
            self.notify_count(1)
        v.require(self.load(DEFER) and self.load(HANDLE) == handle and self.gates == [1]
                  and self.load(ACTIVE) and not self.depth(), "repeats coalesced")
        if self.profile == "before":
            self.store(READY, 1)
        self.advance_ticks(10-self.offset)
        v.require(not self.depth() and self.load(CLOCK) == 100, "still waiting")
        self.events_in.append(EVENT)
        with self.allow(*WORKER), self.ticking():
            self.pulse(self.allocation())
        v.require(self.depth() == 1 and self.load(GATE) and not self.load(DEFER)
                  and self.load(ACTIVE) == ACTIVE and self.expiries == [110]
                  and self.cpu.mem_read(MSG+16*self.visits, 16) == words(OBJECT, EVENT, 0, 0)
                  and self.posts == ([1] if done else []), "expiry posted without calculating")
        if self.profile == "queued":
            self.store(READY, 1)
        self.process()
        v.require(self.load(COUNT) == 1 and self.load(HANDLE) != handle and not self.depth(),
                  "deferred visit started a second interval")
        if self.profile == "late":
            self.store(READY, 1)
            self.expire(False)
            v.require(self.load(FIELD) == COMPLETE and self.load(SEQ+32) == 0x200
                      and not self.posts and not self.cached and not self.depth(),
                      "readiness alone did not revisit")
            self.notify_count(1)
        v.require(self.posts == [1] and not self.load(FIELD) and not self.load(SEQ+32),
                  "single stage completion")

    def revisit(self):
        self.expire(False)
        self.verify_transport()
        late, done = self.profile == "late", self.profile == "done"
        n = 2+int(late)
        v.require(self.expiries == [110*(i+1) for i in range(n)] and not self.load(COUNT)
                  and self.gates == [1]*n and self.visits == self.posted == self.repeats+n+1
                  and self.replies == 1+self.repeats+late and self.words_in == self.replies*4
                  and not self.depth() and self.posts == [1], "worker and transport counts")
        v.require(self.selected == ([(8, 18, 8)] if done else [])+[(4, 10, 7)]
                  and self.cached[-1][0] == 10 and self.cached[-1][3] == 4,
                  "worker sampled the changed state")
        expected = [(3, 18 if done else 10), (4, 0xffffffff), (5, 0xffffffff),
                    (1, 8 if done else 4), (0, 18 if done else 10)]
        if done:
            expected.extend([(3, 10), (1, 4), (0, 10)])
        v.require(self.records == expected, "property publications")


def exercise(r):
    blocked(r, 18, 16)


def sweep(data):
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    frames = sample(data, packets, pixels)
    for i, offset in enumerate((0, 1, 5, 9, 10)):
        for j, profile in enumerate(PROFILES):
            for repeats in (1, 4):
                class Probe(Burst):
                    samples = frames

                Probe.profile, Probe.offset, Probe.repeats = profile, offset, repeats
                r = Probe(data, packets, bool(i%2), bool(j%2), repeats == 1, 14, "first")
                r.finish_start(pixels)
                v.require(r.transmit == WIRE, "no extra transport")
                print("PASS: burst", offset, profile, repeats, r.visits, r.ticks, len(r.records))


if __name__ == "__main__":
    run("v730", exercise, [], "64 priority comparisons after sixteen requests in one interval")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33))
