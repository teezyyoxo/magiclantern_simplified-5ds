# SPDX-License-Identifier: GPL-2.0-or-later
"""V27. Supply the next peer input only after the first state change is queued."""
from itertools import product
from pathlib import Path
import sys

from test_file_busy import BUSY
from test_sender_defaults import (CHANGE, Defaults, GATE, GUI, HALF, LOG, PM, REQUEST, SCHEDULES,
                                  SHUTDOWN, bundle, expected_pixels, neutral, snapshot, stock,
                                  v, verify_v27, words)
from test_v13 import ADAPTER, BEGIN, EXECUTE, INFO, QUEUE, RECV

STATE_TWO = bytes((5, 2, 11, 2, 0))
ACK = bytes((6, 0, 0, 2, 11, 0))
ORDERS = ("silent", "echo", "cancel", "execute", "lost", "media")


class Followup(Defaults):
    trailer = 0

    def finish_property(self, messages):
        if self.trailer:
            self.local_ack()
            messages.append(ACK)
        v.require(not self.acks and not self.load(self.record+12) and
                  self.load(PM+28) == 0xffffffff and self.load(GATE) == 1-self.trailer,
                  "wrong property or sender state")

    def cancel_and_request(self, messages):
        steps = self.cancel_steps()
        if self.trailer:
            steps.append(self.property_done())
        self.incoming(4, steps)
        self.finish_property(messages)
        self.check_tx(messages)
        # The first controller message has already run. Keep the second
        # request identical to the original one, including the last byte.
        self.trailer = 0
        self.next_request(False)
        v.require(not self.fifo and self.load(GUI+12) == 1 and self.load(REQUEST+32) == 0x8000,
                  "new request did not wait for its own stop")

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        self.delivered = None
        self.drive(None, RECV, [(RECV, (QUEUE, None, 0), receive), *self.ctrl_service()])
        self.complete_first(REQUEST)
        self.post_request_change()
        v.require(self.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2),
                  "missing second state change")
        enabled = self.load(GATE)
        self.consume(6, CHANGE, self.services(2, enabled))
        if enabled:
            messages.append(STATE_TWO)
        self.check_tx(messages)

    def after_change(self, case, flag):
        self.first_reply()
        messages = [STATE_TWO]
        self.check_tx(messages)
        self.trailer = flag
        inputs = [0]
        if case == "cancel":
            self.cancel_and_request(messages)
            inputs.extend((4, 0))
        elif case == "echo":
            inputs.append(2)
            steps = [BEGIN, (LOG, (0, 22), 0)]
            if flag:
                steps.append(self.property_done())
            self.incoming(2, steps)
            self.finish_property(messages)
        elif case in ("execute", "lost", "media"):
            inputs.append(3)
            self.incoming(3, [BEGIN, INFO, *self.create(EXECUTE), *self.notify(0)])
            self.pause([*self.stage(0), ADAPTER, *self.notify(1), *self.stage(1),
                        *self.suspend()], 0x80)
            if case == "media":
                v.require(self.media and self.load(BUSY) == 1 and self.load(EXECUTE+32) == 0x80
                          and self.load(self.record+12) == flag, "wrong media hold")
            else:
                self.media_done()
                self.finish_transfer(case == "lost", False)
                self.finish_property(messages)
                self.check_service()
        self.check_messages(messages)
        submitted = case in ("execute", "lost")
        v.require(self.handoffs == ([0x0100180f] if submitted else []) and
                  len(self.writes) == 2*int(submitted) and not self.load(GUI+12) and
                  not self.acks and not self.fifo and self.releases == 1 and
                  self.ring() == self.frozen and self.routes[2:] == [(10, SHUTDOWN, n) for n in inputs],
                  "order, handoff count or window changed")
        return len(messages)


def main(out, rom, dest=None, *, profile=verify_v27):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, case in product((False, True), (False, True), ORDERS):
        for slots, flag in product((2,) if case == "media" else (0, 2),
                                   (0,) if case == "silent" else (0, 1)):
            if dest and (thumb or not busy or not slots):
                continue
            r = Followup(data, packets, thumb, *SCHEDULES[0])
            r.initial, r.rx_initial, r.start_slot = 79, 78, 49
            r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, slots, busy, False
            r.start(pixels)
            count = r.after_change(case, flag)
            if dest:
                snapshot(r, pixels, dest, f"after-change-{case}-{flag}", profile.TAG)
            print("OBSERVED: after change", case, "thumb" if thumb else "arm", busy, slots,
                  "trailer", flag, "local messages", count, "commands", len(r.handoffs))
    print("LIMIT: the peer does not run. Its response and timing are explicit inputs.")
    print("LIMIT: a missing transfer interrupt still asserts after one power submission.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
