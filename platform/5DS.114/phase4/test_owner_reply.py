# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Observe the normal request, then explicitly schedule the owner reply."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_READ, UC_PROT_EXEC

import test_v10
from test_power_inbox import (ALLOC, COPY, HANDLERS, Inbox, OWNER, PACKET, PM, SHUTDOWN,
                              STAGES, bundle, expected_pixels, neutral, parked, profile,
                              snapshot, stock, v, words)
from test_power_registration import TOKEN
from test_v13 import BEGIN, LOG, PM_TASK, STAGE

CHANGE, UPDATE = PM+0xb00, PM+0xc00
SINK = 0x20000000  # Isolated emulator service for the modeled property owner.


class Owner(Inbox):
    absent = False

    def enqueue(self):
        super().enqueue()
        if not self.absent:
            self.cpu.mem_map(SINK, 4096, UC_PROT_READ | UC_PROT_EXEC)
            self.cpu.hook_add(UC_HOOK_CODE, self.step, begin=SINK, end=SINK)
            self.store(PACKET+8, SINK+1)
            self.store(PACKET+16, 99)

    def property_done(self):
        def posted(*values):
            self.acks.append(values[3:])
            return 0
        pc, args, _ = super().property_done()
        return pc, args, posted

    def run_request_task(self, change=None):
        self.acks = []
        self.code += [(0xfe465ce2, 0xfe465d3e), (0xfe465b5a, 0xfe465b5e)]
        super().run_request_task([(ALLOC, (16,), CHANGE), (COPY, (CHANGE+12, None, 4), self.copy),
                                  (STAGE, (PM_TASK, PM, 6, CHANGE, 16), 0)])
        # Restore the older fixture for the unrelated property at termination.
        self.code.remove((0xfe465ce2, 0xfe465d3e))
        self.code.remove((0xfe465b5a, 0xfe465b5e))
        v.require(self.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2) and not self.acks,
                  "expected a four-byte state 2 change request")
        self.code += [(0xfe350274, 0xfe3503d2), (0xfe34fad8, 0xfe34fb02),
                      (0xfe34d714, 0xfe34d8b2), (0xfe3500bc, 0xfe350176), (0xfe0f2c70, 0xfe0f2c7a)]
        service = ((LOG, (0, 3, None, SHUTDOWN), 0) if self.absent else
                   (SINK, (99, CHANGE+12), 0))
        self.consume(6, CHANGE, [service])
        self.quiet()
        v.require(len(self.routes) == 1 and not self.acks and self.load(PM+28) == 0xffffffff,
                  "owner request became a property update")

    def quiet(self):
        v.require(not self.handoffs and not self.writes and not self.fifo and
                  not self.events and not self.media and self.ring() == self.frozen,
                  "unexpected execute, transfer or display change")
        self.check_stage()

    def update(self, value, steps):
        self.cpu.mem_write(UPDATE, words(OWNER, 1, 4, value))
        self.consume(2, UPDATE, [(0xfe52a4cc, (1,), 0), *steps, (LOG, (0, 3, None, SHUTDOWN), 0)])
        v.require(self.routes[1:] == [(2, value)] and self.load(PM+28) == SHUTDOWN and
                  self.load(self.record+12) == 1 and not self.events, "bad owner delivery")

    def call(self, name, args, expected, *steps, **options):
        if name == 0xfe0f2b4d and args == (3,):
            # Replace the V19 direct callback with the manager's update handler.
            self.update(3, steps)
            return
        return super().call(name, args, expected, *steps, **options)

    def check_ack(self, deliver):
        v.require(self.acks == [(TOKEN, SHUTDOWN)] and self.load(self.record+12) == 1 and
                  self.load(PM+28) == SHUTDOWN, "expected a pending completion post")
        if deliver:
            entry = self.load(HANDLERS+5*8)
            self.call(entry, (PM, *self.acks.pop()), self.load(0xa2c8),
                      (LOG, (0, 3, None, SHUTDOWN), 0), (0xfe52a552, (1,), 0))
            v.require(not self.load(self.record+12) and self.load(PM+28) == 0xffffffff,
                      "manager did not retire the active property")

    def check_case(self, case):
        if case in ("absent", "silent", "echo"):
            self.run_request_task()
            if case == "echo":
                self.update(2, [BEGIN, (LOG, (0, 22), 0), self.property_done()])
                self.check_ack(True)
                self.quiet()
            return
        self.finish(window_open=False)
        self.check_ack(case == "execute")
        self.check_file()


class Absent(Owner):
    absent = True


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, slots, when, case in product(
            (False, True), STAGES, (0, 2), ("before", "linked", "after"),
            ("absent", "silent", "echo", "pending", "execute")):
        if dest and (thumb or hold != "frame" or not slots or when != "linked" or
                     case not in ("silent", "execute")):
            continue
        cls = Absent if case == "absent" else Owner
        r = parked(data, packets, pixels, thumb, hold, False, slots, when, cls)
        r.check_case(case)
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "owner-" + case, profile.TAG)
        print("PASS: owner", case, "thumb" if thumb else "arm", hold, slots, when,
              "transfers", len(r.handoffs), "pending posts", len(r.acks))
    print("LIMIT: owner declaration, state updates, interrupt and queue scheduling are modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
