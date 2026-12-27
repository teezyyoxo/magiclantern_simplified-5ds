# SPDX-License-Identifier: GPL-2.0-or-later
"""V27. Retain the sender's initialized data during GUI startup and shutdown."""
from itertools import product
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

import verify_v27
from test_receiver_reply import (CHANGE, GATE, GUI, HALF, HANDLERS, LISTENER, LOCK, LOG, PM, REQUEST,
                                 Reply, SCHEDULES, SHUTDOWN, TOKEN, bundle, expected_pixels, neutral,
                                 snapshot, stock, v, words)


class Defaults(Reply):
    initial_enable = 1

    def startup_sequence(self, gui):
        # Load the sender portion of the same initialized RAM table used
        # by the GUI checks. Leave other fixture allocations untouched.
        cpu = self.cpu
        src, base, end = struct.unpack("<III", cpu.mem_read(0xfe0a0120, 12))
        v.require((src, base, end) == (0xfeeaa720, 0x4000, 0x1a770), "initialized RAM table")
        self.copy(LISTENER, src+LISTENER-base, 0x60)
        v.require(self.load(GATE) == 1 and not self.load(LISTENER+40), "sender defaults")
        self.transitions = []
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.transition, begin=GATE, end=GATE+3)
        super().startup_sequence(gui)

    def transition(self, cpu, access, addr, size, value, data):
        v.require(addr == GATE and size == 4, "unexpected sender state store")
        self.transitions.append((cpu.reg_read(UC_ARM_REG_PC), value))

    def initialize_listener(self, rom):
        v.require(self.load(LISTENER) == self.load(0xfe54b9b4) and
                  self.load(GATE) == 1 and not self.transitions, "unexpected startup transition")

    def local_ack(self):
        v.require(self.acks == [(TOKEN, SHUTDOWN)] and self.load(GATE) == 1,
                  "expected one queued completion with sender enabled")
        self.call(self.load(HANDLERS+40), (PM, *self.acks.pop()), self.load(0xa2c8),
                  (LOG, (0, 3, None, SHUTDOWN), 0), *self.services(3, True),
                  (0xfe52a552, (1,), 0))
        v.require(not self.load(GATE) and self.transitions == [(0xfe54bb4c, 0)],
                  "unexpected sender transition")

    def first_reply(self):
        self.first = self.event_ptr
        self.deliver_first()
        self.complete_first(REQUEST)
        self.post_request_change()
        v.require(self.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2) and
                  self.load(GATE) == 1 and not self.transitions, "unexpected pre-reply state")
        if self.trailer:
            self.local_ack()
        v.require(not self.acks and self.load(PM+28) == 0xffffffff and
                  not self.load(self.record+12), "incomplete property bookkeeping")
        self.consume(6, CHANGE, self.services(2, not self.trailer))
        expected = bytes((6, 0, 0, 2, 11, 0)) if self.trailer else bytes((5, 2, 11, 2, 0))
        self.check_tx([expected])
        v.require(self.transitions == ([(0xfe54bb4c, 0)] if self.trailer else []) and
                  self.load(GATE) == 1-self.trailer and not self.fifo and self.releases == 1
                  and self.ring() == self.frozen, "unexpected state at property send")


def main(out, rom, dest=None, *, profile=verify_v27):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, point, slot, trailer in product(
            (False, True), (False, True), (0, HALF, 2*HALF-1), (0, 48, 49), (0, 1)):
        if dest and (thumb or not busy or point != HALF or slot != 49):
            continue
        r = Defaults(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial, r.start_slot, r.trailer = 79, 79, slot, trailer
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], point, 2, busy, False
        r.start(pixels)
        r.first_reply()
        if dest:
            snapshot(r, pixels, dest, f"sender-default-{trailer}", profile.TAG)
        print("OBSERVED: initial sender", "thumb" if thumb else "arm", busy, point, slot,
              "trailer", trailer, "enabled", r.load(GATE), "ack" if trailer else "change")
    print("LIMIT: the two final input bytes are alternatives. No physical traffic was observed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
