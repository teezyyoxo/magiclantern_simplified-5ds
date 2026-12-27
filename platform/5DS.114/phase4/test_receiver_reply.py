# SPDX-License-Identifier: GPL-2.0-or-later
"""V26. Distinguish an acknowledgement, a state change and a local transmit slot."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE

from test_power_bridge import CHANGE, TOKEN
from test_receiver import (COPY, GUI, HALF, HANDLERS, LISTENER, LOCK, LOG, PM, RX, SHUTDOWN,
                           SCHEDULES, Receiver, bundle, expected_pixels, neutral, snapshot, stock,
                           v, verify_v26, words)
from test_v13 import REQUEST
from test_v10 import RW

TX_TABLE, BUFFERS, SIGNAL = 0x30784, 0x3190000, 0x3194000
GATE = LISTENER+0x2c


class Reply(Receiver):
    initial_enable = 0

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.code += [(0xfe54b7d8, 0xfe54b7f4), (0xfe54b73c, 0xfe54b78c),
                      (0xfe54bb48, 0xfe54bb58), (0xfe54b93a, 0xfe54b93c),
                      (0xfe323c46, 0xfe323cae)]
        # The transport uses a separate 50-element output ring. Direct the
        # notification store into fixture RAM and never run a peripheral.
        self.cpu.mem_map(BUFFERS, 0x5000, RW)
        self.notifications = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.notify_sender, begin=SIGNAL, end=SIGNAL+3)
        self.store(RX+44, SIGNAL)
        self.store(RX+12, self.start_slot)
        for i in range(50):
            self.store(TX_TABLE+4*i, BUFFERS+256*i)
        v.require(not self.load(LISTENER+40) and self.load(GATE) == self.initial_enable,
                  "unexpected initial sender")

    def notify_sender(self, cpu, access, addr, size, value, unused):
        v.require(addr == SIGNAL and size == 4 and value != 0, "unexpected sender notification")
        self.notifications.append(value)

    def enable(self):
        self.call(0xfe54bb51, (), 1)
        v.require(self.load(GATE) == 1, "missing sender flag")

    def services(self, size, enabled):
        steps = [(COPY, (None, None, size), self.copy)]
        if enabled:
            steps.extend([LOCK[0], (COPY, (None, None, size+3), self.copy),
                          (0xfe3f3daa, (0x99,), 0)])
        return steps

    def check_messages(self, messages):
        v.require(self.load(RX+12) == (self.start_slot+len(messages)) % 50,
                  "transmit queue count or wrap")
        for i, message in enumerate(messages):
            ptr = BUFFERS+256*((self.start_slot+i) % 50)
            v.require(self.cpu.mem_read(ptr+2, 1) == b"\x01" and
                      self.cpu.mem_read(ptr+5, len(message)) == message, "wrong local message")
        v.require(len(self.notifications) == len(messages) and bool(self.load(SIGNAL)) == bool(messages),
                  "unexpected property signal")

    def check_tx(self, messages, *, gui_depth=0):
        self.check_messages(messages)
        v.require(not self.writes and not self.handoffs and self.load(GUI+12) == gui_depth,
                  "unexpected GUI count or power command")

    def reply(self, start, reopen):
        self.first = self.event_ptr
        self.deliver_first()
        self.complete_first(REQUEST)
        self.post_request_change()
        v.require(self.acks == [(TOKEN, SHUTDOWN)] and
                  self.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2),
                  "missing acknowledgement or state change")
        if start:
            self.enable()
        self.call(self.load(HANDLERS+40), (PM, *self.acks.pop()), self.load(0xa2c8),
                  (LOG, (0, 3, None, SHUTDOWN), 0), *self.services(3, start),
                  (0xfe52a552, (1,), 0))
        v.require(self.load(PM+28) == 0xffffffff and not self.load(self.record+12)
                  and not self.load(GATE), "incomplete acknowledgement")
        messages = [bytes((6, 0, 0, 2, 11, 0))] if start else []
        self.check_tx(messages)
        if reopen:
            self.enable()
        self.consume(6, CHANGE, self.services(2, reopen))
        if reopen:
            messages.append(bytes((5, 2, 11, 2, 0)))
        self.check_tx(messages)
        return len(messages)


MODES = {(False, False): "closed", (True, False): "ack",
         (False, True): "change", (True, True): "both"}


def main(out, rom, dest=None, *, profile=verify_v26):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, slot, flags in product((False, True), (False, True), (0, 48, 49), MODES):
        if dest and (thumb or not busy or slot != 49):
            continue
        r = Reply(data, packets, thumb, *SCHEDULES[0])
        r.initial, r.rx_initial, r.start_slot = 79, 79, slot
        r.source, r.count, r.slots, r.busy, r.is_abort = data[0], HALF, 2, busy, False
        r.start(pixels)
        count = r.reply(*flags)
        v.require(count == sum(flags) and r.releases == 1 and not r.acks and
                  r.ring() == r.frozen, "wrong local reply count or GUI state")
        if dest:
            snapshot(r, pixels, dest, "reply-"+MODES[flags], profile.TAG)
        print("OBSERVED: reply", MODES[flags], "thumb" if thumb else "arm", busy, slot,
              "queued", count, "signals", len(r.notifications))
    print("LIMIT: enabling the sender is a test input. No delivery to a real peer is modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
