# SPDX-License-Identifier: GPL-2.0-or-later
"""V771–780. Recalculate on a storage event with a silent peer."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3

from test_startup_calculation import (COMPLETE, Calculation, EVENT, FIELD, OBJECT, SEQ, SIGNAL,
                                      WIRE, expected_pixels, sample, stock)
from test_startup_resource import TRACE
from test_startup_resource_interval import COUNT, DEFER, GATE
from test_startup_resource_ready_gate import APPLY, PROPERTY, READY, RECORD, install, record, trial
from test_startup_worker import MSG, STAGE, TASK, WORKER
from test_usb_replay import bundle, run, v, verify_v33

RESULT = [(3, 18), (4, 0xffffffff), (5, 0xffffffff), (1, 8), (0, 18)]


class Publication(Calculation):
    mode = "waiting"

    def step(self, cpu, pc, size, data):
        if pc == 0xfe40f7d6 and cpu.reg_read(UC_ARM_REG_R1) == PROPERTY:
            v.require(self.line is None and cpu.reg_read(UC_ARM_REG_R0) == OBJECT
                      and self.events_in[self.visits] == PROPERTY
                      and cpu.reg_read(UC_ARM_REG_R2) == RECORD
                      and not cpu.reg_read(UC_ARM_REG_R3), "storage event envelope")
            self.visits += 1
            return
        super().step(cpu, pc, size, data)

    def prepare(self, first_side, second_side):
        if self.events_in[self.visits] != PROPERTY:
            calls, expected = super().prepare(first_side, second_side)
            if self.visits > 1 and not self.load(READY) and self.load(GATE) and self.load(FIELD):
                for call in SIGNAL:
                    calls.remove(call)
            return calls, expected
        self.actions_seen, self.poll_results = [], []
        self.processing = True
        return deque([(0x1284, (MSG+16*self.visits,), 0), TRACE, *self.services, TRACE]), [APPLY]

    def publish(self, slot, value):
        signal = self.load(GATE) and self.load(FIELD) and slot == 0 and value == 1
        self.services = record(self, slot, value, SIGNAL if signal else [])
        self.events_in.append(PROPERTY)
        with self.allow(*WORKER):
            self.call(STAGE, (TASK, OBJECT, PROPERTY, RECORD, 0), 0, self.allocation())
        self.process()
        v.require(self.load(READY+4*slot) == value and not self.depth(), "property consumption")

    def advance_ticks(self, n):
        with self.ticking():
            for _ in range(n):
                self.pulse()

    def client(self):
        self.scenario()
        self.measure()

    def scenario(self):
        self.process()
        install(self)
        self.notify_count(0)
        v.require(not self.posts and not self.records and self.load(FIELD) == COMPLETE
                  and self.load(SEQ+32) == 0x200, "peer count alone insufficient")
        self.advance_ticks(self.offset)
        if self.delivery_order == "silent":
            return
        self.publish(int(self.delivery_order == "other"), int(self.delivery_order != "zero"))
        if self.delivery_order == "repeat":
            self.publish(0, 1)
        if self.offset < 11:
            v.require(self.load(DEFER) and not self.records and not self.posts, "still deferred")
            self.advance_ticks(10-self.offset)
            self.events_in.append(EVENT)
            with self.allow(*WORKER), self.ticking():
                self.pulse(self.allocation())
            v.require(self.depth() == 1 and not self.posts and not self.records, "queued only")
            self.process()
        elif self.delivery_order == "repeat":
            v.require(self.posts == [1] and self.load(DEFER), "repeat after release")
            self.events_in.append(EVENT)
            self.expire(True)
            self.process()
        self.expire(False)

    def revisit(self):
        self.verify_transport()
        v.require(self.visits == self.posted == len(self.events_in)
                  and self.posts == [1] and not self.load(SEQ+32), "one final post")

    def measure(self):
        self.initial_releases = len(self.posts)
        ready = self.delivery_order in ("ready", "repeat")
        silent = self.delivery_order == "silent"
        times = [110] if silent else [110, max(110, self.offset*10)+110]
        if self.delivery_order == "repeat" and self.offset >= 11:
            times.append(times[-1]+110)
        v.require(self.replies == 1 and self.words_in == 4 and self.transmit == WIRE
                  and self.reads == [6]*len(times) and not self.depth() and not self.load(COUNT)
                  and self.visits == self.posted == len(self.events_in) and self.expiries == times,
                  "one peer frame and no autonomous second request")
        v.require(self.posts == ([1] if ready else []) and self.records == (RESULT if ready else [])
                  and self.load(FIELD) == (0 if ready else COMPLETE)
                  and self.load(SEQ+32) == (0 if ready else 0x200), "callback ownership")
        # The enclosing startup needs its remaining bit released to proceed.
        # After measuring each negative control, supply the correct property.
        if not ready:
            self.publish(0, 1)
            self.expire(False)
            times.append(440 if silent else times[-1]+110)
            v.require(self.replies == 1 and self.words_in == 4 and self.transmit == WIRE
                      and self.reads == [6]*len(times) and self.expiries == times
                      and self.posts == [1] and self.records == RESULT and not self.load(FIELD)
                      and not self.load(SEQ+32) and not self.depth() and not self.load(COUNT),
                      "correction without another peer frame")


def exercise(r):
    trial(r, 0, 1, 11)


def sweep(data):
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    frames = sample(data, packets, pixels)
    for i, order in enumerate(("ready", "repeat", "other", "zero", "silent")):
        for offset in ((33,) if order == "silent" else (0, 5, 10, 11, 16)):
            for pool in (False, True):
                class Probe(Publication):
                    samples = frames

                Probe.delivery_order, Probe.offset = order, offset
                r = Probe(data, packets, bool(i%2), pool, offset == 10, 14, "first")
                r.finish_start(pixels)
                print("PASS: publication", order, offset, pool, r.visits, r.expiries, r.initial_releases)


if __name__ == "__main__":
    run("v780", exercise, [], "64 storage properties delivered immediately after a quiet timer expiry")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33))
