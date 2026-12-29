# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Replay both timed sends against a separately initialized manager."""
from gc import collect
from pathlib import Path
import sys

from test_startup_delivery import FIRST, Delivery, expected_pixels
from test_startup_drive_activity import (CASES, COUNT, FILE_THREAD, DriveCallback, bundle,
                                         run_pair, stock, v, verify_v33)
from test_startup_workers import CURRENT, EVENT


class Sender(DriveCallback):
    def at_return(self):
        # Both registrations have returned. Leave the last sweep pending.
        v.require(self.load(CURRENT) == FILE_THREAD and self.sampling and len(self.posts) == 2
                  and self.load(EVENT+32) == 32, "sender boundary")

    def check_result(self):
        self.check_drive()
        combined = self.profile == "combined"
        v.require(self.now == (1142 if combined else 6506) and self.load(COUNT) == (2 if combined else 1)
                  and self.diagnostic is None and self.joint is None, "sender timing")
        self.messages = [bytes(self.cpu.mem_read(ptr, 32)) for ptr in self.drive_packets]


class Receiver(Delivery):
    profile_name = "ready"

    def replay_packets(self, messages):
        self.prepare_delivery()
        # Transfer contents only. These packets have no sender heap pointers.
        # Ignore the receiver fixture's own send and use two new packet slots.
        v.require(len(messages) == 2 and not self.load(0x491c), "incoming pair")
        for self.copies, message in enumerate(messages, 1):
            ptr = FIRST+64*self.copies
            self.cpu.mem_write(ptr, message)
            self.subscribe(ptr)
            self.delivering = True
            before = len(self.power_requests)
            for value in (1, 2, 1, 1):
                self.notify_drive(0, value, 1)
            self.notify_drive(1, 3, 2)
            self.notify_drive(2, 77, 77)
            self.notify_drive(3, 3, 1)
            self.delivering = False
            v.require(self.power_requests[before:] == [(0x80020001, 0)]*2
                      and self.drive_state == [1, 1, 2, 77], "matched property sequence")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    cases = [(False, True, True, 14), (True, False, False, 0)]
    runs = 0
    for name, times in CASES.items():
        for sender, args in zip(run_pair(Sender, data, packets, name, times), cases, strict=True):
            receiver = Receiver(data, packets, *args, "last")
            receiver.check_path()
            receiver.check_lines(1)
            receiver.finish_start(pixels)
            receiver.replay_packets(sender.messages)
            runs += 1
            del receiver
            collect()
        print("PASS:", name, "2 packet pairs, same shared-key change requests before and after")
    v.require(runs == 4, "paired coverage")
    print("PASS: 8 starts, 4 sender and receiver pairs, 56 notifications and 84 drive callbacks")
    print("LIMIT: in-memory handoff across independent starts. Arrival times and values are supplied.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
