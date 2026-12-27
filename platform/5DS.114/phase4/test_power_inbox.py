# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Replay the two registration messages with empty property lists."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2, UC_ARM_REG_R3

import test_v10
from test_file_busy import Trace, SCHEDULES, Waiting, bundle, expected_pixels, neutral, snapshot, stock, v
from test_first_display import STAGES
from test_power_registration import RECORDS, TOKEN, VALUE
from test_startup_services import ALLOC, POWER, words
from test_v13 import ABORT, PM, SHUTDOWN
import verify_v21 as profile

LISTS, HANDLERS = 0x30860, 0xfe9fb624
PACKET, OWNER = PM+0x900, PM+0xa00
FREE, COPY = 0xfe3f4520, 0xfe3f4528
DURING = {"token": 0xfe34ff60, "link": 0xfe350004, "linked": 0xfe350024}


class Inbox(Trace):
    token_at_setup = 0

    def setup_power(self, rom, abort):
        super().setup_power(rom, abort)
        self.prop, self.prop_index = (ABORT, 2) if abort else (SHUTDOWN, 0)
        self.record = RECORDS + self.prop_index*64
        self.pending_packet = False
        self.routes = []
        self.code += [(0xfe34d594, 0xfe34d6cc), (0xfe3518f0, 0xfe35190e),
                      (0xfe34f856, 0xfe34f97a), (0xfe34ff1a, 0xfe35008a),
                      (0xfe0f2c7a, 0xfe0f2d3c)]
        self.store(PM+28, 0xffffffff)
        # All six keys are in class 3. Start with circular, empty lists.
        self.cpu.mem_map(0x30000, 4096, test_v10.RW)
        for bucket in range(LISTS+312, LISTS+416, 8):
            self.cpu.mem_write(bucket, words(bucket, bucket))
        for i in range(6):
            self.call(0xfe34d5e7, (self.load(self.power_packet+16+i*4),), 0)
        self.cpu.hook_add(UC_HOOK_CODE, self.callback, begin=0xfe0f2c7a, end=0xfe0f2c7a)
        if self.when in DURING:
            pc = DURING[self.when]
            self.cpu.hook_add(UC_HOOK_CODE, self.enqueue_during, begin=pc, end=pc)

    def enqueue_during(self, cpu, pc, size, data):
        if self.pending_packet or (self.when != "token" and
                                   self.load(self.record) != self.prop):
            return
        v.require(self.load(0x4914) == TOKEN and not self.load(self.record+8),
                  "arrival outside registration")
        head = self.record+28
        expected = {"token": 0, "link": head, "linked": TOKEN+12+12*self.prop_index}
        v.require(self.load(head) == expected[self.when], "wrong link at arrival")
        self.enqueue()

    def enqueue(self):
        v.require(not self.pending_packet and not self.routes, "second owner packet")
        # One synthetic owner declaration carrying the first four-byte value.
        # Arrival queues work. The single manager consumes it after return.
        self.cpu.mem_write(PACKET, words(self.prop, 0, 0, 0, 0, 0, 4, 0))
        self.pending_packet = True

    def callback(self, cpu, pc, size, data):
        ptr = cpu.reg_read(UC_ARM_REG_R2)
        if ptr == VALUE:
            v.require(self.events == [(SHUTDOWN, 3)] and self.load(ptr) == 3 and
                      cpu.reg_read(UC_ARM_REG_R0) == SHUTDOWN, "wrong external execute")
            return
        v.require(cpu.reg_read(UC_ARM_REG_R0) == self.prop and
                  cpu.reg_read(UC_ARM_REG_R2) == self.record+4 and
                  cpu.reg_read(UC_ARM_REG_R3) == 4 and self.load(0x4914) == TOKEN and
                  self.load(self.record+8) == 4 and self.load(self.record+24) == OWNER,
                  "callback missing token, value or owner")
        self.routes.append((self.handler, self.load(self.record+4)))

    def consume(self, kind, packet, steps):
        self.handler = kind
        entry = self.load(HANDLERS + kind*8)
        self.call(entry, (PM, packet), self.load(0xa2c8), *steps, (FREE, (packet,), 0),
                  limit=5000)

    def declare(self, route):
        v.require(self.pending_packet, "owner packet missing")
        self.pending_packet = False
        allocate = [(ALLOC, (36,), self.record)] if self.when == "before" else []
        self.consume(0, PACKET, [*allocate, (COPY, (self.record+4, PACKET+28, 4), self.copy),
                                 (ALLOC, (24,), OWNER), *route])
        v.require(self.load(OWNER) == self.prop and self.load(self.record+24) == OWNER,
                  "missing owner registration")

    def register_power(self, route):
        steps = [(ALLOC, (84,), TOKEN)]
        for i in range(6):
            if i == self.prop_index and self.when == "before":
                steps.extend(route)
            else:
                steps.append((ALLOC, (36,), RECORDS+64*i))
        self.consume(3, self.power_packet, steps)
        for i in range(6):
            record = RECORDS+64*i
            node = TOKEN+12+12*i
            self.call(0xfe34d5e7, (self.load(self.power_packet+16+i*4),), record)
            v.require(self.load(record+28) == self.load(record+32) == node and
                      self.cpu.mem_read(node, 12) == words(record+28, record+28, TOKEN),
                      "missing subscriber link")

    def call(self, name, args, expected, *steps, **options):
        if name in (0xfe0f2b4d, 0xfe0f2aa7) and args == (0,):
            before = self.when == "before"
            if before:
                self.enqueue()
                self.declare([])
            self.register_power(steps if before else [])
            if not before:
                if self.when == "after":
                    self.enqueue()
                self.declare(steps)
            v.require(self.routes == [(3 if before else 0, 0)] and not self.pending_packet,
                      "wrong request path")
            return
        return super().call(name, args, expected, *steps, **options)

    def property_steps(self):
        if self.load(PM+28) != self.prop:
            return []
        return super().property_steps()


def parked(data, packets, pixels, thumb, hold, abort, slots, when, cls=Inbox):
    r = cls(data, packets, thumb, *SCHEDULES[0])
    r.hold, r.slots, r.skip, r.when = hold, slots, False, when
    try:
        r.start(pixels)
    except Waiting:
        v.require(STAGES[r.index] == hold, "wrong display wait")
    else:
        raise AssertionError("GUI unexpectedly advanced")
    r.prepare(data[0], abort)
    r.direct()
    return r


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, abort, slots, when in product(
            (False, True), STAGES, (False, True), (0, 2), ("before", *DURING, "after")):
        if dest and (thumb or hold != "frame" or not abort or not slots or when not in ("before", "link")):
            continue
        r = parked(data, packets, pixels, thumb, hold, abort, slots, when)
        r.finish(window_open=False)
        r.check_file()
        v.require(r.events == ([] if abort else [(SHUTDOWN, 3)]), "unexpected execute injection")
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "inbox-" + when, profile.TAG)
        print("PASS: empty lists", "thumb" if thumb else "arm", hold,
              "abort" if abort else "normal", slots, when, r.routes)
    print("LIMIT: synthetic owner declaration and serial dispatch. Normal execute supplied separately.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
