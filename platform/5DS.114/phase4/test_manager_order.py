# SPDX-License-Identifier: GPL-2.0-or-later
"""V25. Compare serialized and overlapping receives at the registered property manager."""
from itertools import product
from pathlib import Path
import sys

import verify_v25
from test_cancel_controller import (BEGIN, EXECUTE, GUI, H, HALF, IDLE, INFO, LOG, PIXELS, QUEUE,
                                    RECV, REQUEST, SCHEDULES, W, Controller, bundle, expected_pixels,
                                    neutral, power_state, snapshot, stock, v)
from test_power_bridge import Bridge, HANDLERS, PM, SHUTDOWN, TOKEN, words
from test_start_cancel import Cancel, REQUESTED
from test_v12 import LOCK
from test_v13 import CTRL, MUTEX

SECOND = PM+0xe00
CASES = ("serial", "lost", "pending", "cancel", "replace", "in-flight")


class Manager(Controller, Bridge):
    # Bridge consumes property messages. Drive GUI delivery explicitly.
    consume = Bridge.consume
    when, hold, skip, during = "native", None, False, False

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        # Same idle controller as the post-start power tests. Keep the
        # actual startup file and property objects and their subscriptions.
        for addr, value in [(0xda6c, MUTEX), (0xda74, CTRL), (0xd2a0, CTRL),
                            (0xd2b4, 23), (CTRL, 0xfe6dd797)]:
            self.store(addr, value)

    def outstanding(self, count):
        v.require(not self.load(PM+24) and self.load(PM+28) == SHUTDOWN and
                  self.load(self.record+12) == count, "wrong outstanding property count")

    def overlap(self, value, steps):
        # This is a second modeled receive, not a call to the power
        # subscriber. Do not change the active key, count or owner.
        # Bridge.incoming deliberately supports only idle inputs.
        self.outstanding(1)
        self.store(PM+24, 1)
        self.cpu.mem_write(SECOND, words(2, self.channel, SECOND+32, 2, 1))
        self.store(SECOND+32, value)
        before = len(self.routes)
        self.handler = 10
        self.call(self.load(HANDLERS+80), (PM, SECOND), self.load(0xa2c8),
                  (LOG, (0, 6, None, 0x97c), 0), (LOG, (0, 22, None, SHUTDOWN), 0),
                  *steps, (LOG, (0, 3, None, SHUTDOWN), 0), *LOCK, limit=5000)
        self.outstanding(2)
        v.require(self.routes[before:] == [(10, SHUTDOWN, value)], "subscriber missed update")

    def cancel_steps(self):
        return [BEGIN, INFO, (0xfe52a552, (0x8c,), 0), (LOG, (0, 5), 0),
                (0xfe3f3f5a, (self.q, 0), 0), (0xfe5eccce, (), 0),
                (0xfe5dfbc0, (0, 0), 0), INFO]

    def cancel_input(self):
        self.overlap(4, [*self.cancel_steps(), self.property_done()])
        v.require(self.acks == [(TOKEN, SHUTDOWN)] and power_state(self) == IDLE and
                  not self.fifo and not self.sent, "unexpected cancellation")

    def cancel_completion(self):
        # Only consume the one completion actually posted. One remains due.
        self.call(self.load(HANDLERS+40), (PM, *self.acks.pop()), 0,
                  (LOG, (0, 3, None, SHUTDOWN), 0))

    def early_cancel(self):
        self.cancel_input()
        self.cancel_completion()
        self.outstanding(1)

    def next_request(self, overlap):
        self.prepare_refresh()
        addr = EXECUTE if overlap else REQUEST
        receive = self.overlap if overlap else self.incoming
        receive(0, [BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0), *self.create(addr), *self.producer()])
        v.require(power_state(self) == (addr, 0, 0, 1) and self.load(addr+32) == 0x8000 and
                  not self.fifo and self.first != self.event_ptr and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  self.cpu.mem_read(self.first, 16) == self.event_bytes, "second GUI event")

    def run_request_task(self, change=None):
        self.complete_request(number=2)

    def serialized(self, lost):
        self.deliver_first()
        self.complete_first(REQUEST)
        self.outstanding(1)
        self.complete_request()
        Cancel.cancel(self)
        self.next_request(False)

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        self.delivered = None
        self.drive(None, RECV, [(RECV, (QUEUE, None, 0), receive), *self.ctrl_service()])
        self.complete_first(REQUEST)
        v.require(not self.load(GUI+12), "second stop not consumed")
        # Only this control supplies an explicit execute after the new request.
        self.finish(lost=lost, window_open=False)
        # This is a property acknowledgement, independent of the TX interrupt.
        self.acknowledge()
        self.check_service()
        v.require(self.routes[2:] == [(10, SHUTDOWN, n) for n in (0, 4, 0, 3)] and
                  self.handoffs == [0x0100180f] and len(self.writes) == 2 and
                  not self.acks and not self.fifo, "unexpected serialized transfer")

    def observe(self, pixels, case):
        self.first = self.event_ptr
        self.outstanding(1)
        v.require(power_state(self) == REQUESTED and not self.acks and not self.sent and
                  self.routes[2:] == [(10, SHUTDOWN, 0)], "wrong initial request")
        if case in ("serial", "lost"):
            self.serialized(case == "lost")
        else:
            if case == "in-flight":
                self.deliver_first()
            if case != "pending":
                self.early_cancel()
            replace = case in ("replace", "in-flight")
            if replace:
                self.next_request(True)
            if case != "in-flight":
                self.deliver_first()
            if case != "pending":
                self.complete_first(EXECUTE if replace else 0)
            self.outstanding(1+int(replace))
            v.require(self.load(GUI+12) == int(replace) and not self.sent and not self.acks
                      and not self.handoffs and not self.writes, "premature outgoing request")
        v.require(self.releases == 1 and self.ring() == self.frozen and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "unexpected release or redraw")


def main(out, rom, dest=None, *, profile=verify_v25):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, point, busy, case in product((False, True), (0, HALF, 2*HALF-1), (False, True), CASES):
        for slots in ((0, 2) if case in ("serial", "lost") else (2,)):
            if dest and (thumb or not busy or point != HALF or not slots):
                continue
            r = Manager(data, packets, thumb, *SCHEDULES[0])
            r.source, r.count, r.slots, r.busy, r.is_abort = data[0], point, slots, busy, False
            r.start(pixels)
            r.observe(pixels, case)
            if dest:
                snapshot(r, pixels, dest, "manager-"+case, profile.TAG)
            print("OBSERVED: manager", case, "thumb" if thumb else "arm", point, busy, slots,
                  "outstanding", r.load(r.record+12), "GUI", r.load(GUI+12),
                  "stages", list(r.fifo), "commands", len(r.handoffs))
    print("LIMIT: the handler consumes simulated receives. Producer timing and real power-off unknown.")
    print("LIMIT: lost transfer interrupt still asserts. Never assume success or retry.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
