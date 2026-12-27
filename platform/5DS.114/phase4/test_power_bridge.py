# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Replay both Canon power property registrations up to the peer boundary."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2, UC_ARM_REG_R3

import test_v10
from test_owner_reply import CHANGE
from test_power_inbox import (ALLOC, COPY, HANDLERS, Inbox, OWNER, PACKET, PM, POWER,
                              RECORDS, SHUTDOWN, ABORT, STAGES, TOKEN, bundle,
                              expected_pixels, neutral, parked, snapshot, stock, v, words)
from test_v12 import LOCK
from test_v13 import BEGIN, LOG, PM_TASK, STAGE, Power
import verify_v22 as profile

TABLE = PM+0xd00
ROWS = 0xfe9fbf24


class Bridge(Inbox):
    def peripherals(self):
        # Subscription delivered the real defaults for both power keys.
        # These enable the peripheral calls omitted by the empty-list control.
        return Power.peripherals(self)

    def callback(self, cpu, pc, size, unused):
        prop = cpu.reg_read(UC_ARM_REG_R0)
        addr = cpu.reg_read(UC_ARM_REG_R2)
        v.require(prop in (SHUTDOWN, ABORT) and self.load(0x4914) == TOKEN and
                  addr == RECORDS+(128 if prop == ABORT else 0)+4 and
                  cpu.reg_read(UC_ARM_REG_R3) == 4, "unexpected subscriber value")
        self.routes.append((self.handler, prop, self.load(addr)))

    def install(self):
        # Keep the two owner records, their initial values and all callbacks
        # created by the ROM. Only the heap and the task schedule are modeled.
        self.code += [(0xfe2e1458, 0xfe2e14a4), (0xfe350a5a, 0xfe350b1c),
                      (0xfe0f2c70, 0xfe0f2c7a), (0xfe34fb02, 0xfe34fc78),
                      (0xfe34fd24, 0xfe34ff1a), (0xfe2e1350, 0xfe2e1406),
                      (0xfe34d714, 0xfe34d8b2), (0xfe3500bc, 0xfe350176),
                      (0xfe2de7e2, 0xfe2de7f8), (0xfe2ddb94, 0xfe2ddbb4),
                      (0xfe350274, 0xfe3503d2)]
        self.acks = []
        self.sent = []
        self.channel = 12 if self.abort else 11
        steps = [(0xfe464784, (1, 8), TABLE)]
        for i in range(2):
            record = RECORDS+128*i
            steps.extend([(ALLOC, (36,), record), (COPY, (record+4, ROWS+16*i+12, 4), self.copy),
                          (ALLOC, (24,), OWNER+32*i)])
        self.call(0xfe2e1459, (), None, *steps)
        for i, prop in enumerate((SHUTDOWN, ABORT)):
            owner, row = OWNER+32*i, ROWS+16*i
            v.require(self.load(TABLE+4*i) == self.load(RECORDS+128*i+24) == owner and
                      self.cpu.mem_read(owner, 24) == words(prop, 0xfe2de7e3, row, 0xfe2ddb95, row, 0),
                      "unexpected property owner")
        steps = [(ALLOC, (84,), TOKEN), BEGIN, (LOG, (0, 22), 0),
                 (ALLOC, (36,), RECORDS+64), (LOG, (0, 22), 0)]
        steps.extend((ALLOC, (36,), RECORDS+i*64) for i in range(3, 6))
        self.consume(3, self.power_packet, steps)
        v.require(self.routes == [(3, SHUTDOWN, 255), (3, ABORT, 0xffffffff)] and
                  not self.handoffs and not self.fifo, "registration defaults")

    def incoming(self, value, steps):
        # Model one receive descriptor. The stock group lookup, payload
        # update, subscriber and completion bookkeeping all run in Unicorn.
        v.require(not self.load(PM+24) and self.load(PM+28) == 0xffffffff and
                  not self.acks, "previous property still in progress")
        self.store(PM+24, 1)
        self.cpu.mem_write(PACKET, words(2, self.channel, PACKET+32, 2, 1))
        self.store(PACKET+32, value)
        self.handler = 10
        count = len(self.routes)
        self.call(self.load(HANDLERS+80), (PM, PACKET), self.load(0xa2c8),
                  (0xfe52a4cc, (1,), 0), *steps, (LOG, (0, 3, None, self.prop), 0),
                  *LOCK, limit=5000)
        v.require(self.routes[count:] == [(10, self.prop, value)] and not self.load(PM+24)
                  and self.load(PM+28) == self.prop and self.load(self.record+12) == 1,
                  "wrong inbound property route")

    def call(self, name, args, expected, *steps, **options):
        if name in (0xfe0f2b4d, 0xfe0f2aa7):
            if args == (0,):
                self.install()
            self.incoming(args[0], steps)
            return
        return super().call(name, args, expected, *steps, **options)

    def property_done(self):
        def post(*values):
            self.acks.append(values[3:])
            return 0
        pc, args, _ = super().property_done()
        return pc, args, post

    def acknowledge(self):
        v.require(self.acks == [(TOKEN, self.prop)], "missing or duplicate completion")
        self.call(self.load(HANDLERS+40), (PM, *self.acks.pop()), self.load(0xa2c8),
                  (LOG, (0, 3, None, self.prop), 0), (0xfe54b7d8, (2, self.channel), 0),
                  (0xfe54bb48, (), 0), (0xfe52a552, (1,), 0))
        v.require(self.load(PM+28) == 0xffffffff and not self.load(self.record+12),
                  "completion did not clear active state")

    def run_request_task(self, change=None):
        self.complete_request()

    def post_request_change(self):
        # The manager gets an acknowledgement before the state 2 change.
        code = [(0xfe465ce2, 0xfe465d3e), (0xfe465b5a, 0xfe465b5e)]
        self.code.extend(code)
        Power.run_request_task(self, [(ALLOC, (16,), CHANGE), (COPY, (CHANGE+12, None, 4), self.copy),
                                      (STAGE, (PM_TASK, PM, 6, CHANGE, 16), 0)])
        for pair in code:
            self.code.remove(pair)

    def complete_request(self, *, number=1):
        def send(group, channel, length, buf):
            self.sent.append(bytes(self.cpu.mem_read(buf, length)))
            return 0

        self.post_request_change()
        self.acknowledge()
        v.require(self.cpu.mem_read(CHANGE, 16) == words(1, SHUTDOWN, 4, 2), "wrong change")
        self.consume(6, CHANGE, [(0xfe54b73c, (2, 11, 2, None), send)])
        v.require(self.sent == [bytes((2, 0))]*number and not self.writes and not self.handoffs and
                  len(self.routes) == 2*number+1 and not self.acks, "request became execute")

    def verify_case(self, case):
        if case in ("silent", "echo"):
            self.run_request_task()
            if case == "echo":
                self.incoming(2, [BEGIN, (LOG, (0, 22), 0), self.property_done()])
                self.acknowledge()
            v.require(not self.handoffs and not self.writes and not self.fifo and
                      not self.media and self.ring() == self.frozen, "unexpected transfer")
            self.check_stage()
            return
        self.finish(lost=case == "lost", window_open=False)
        v.require(self.routes[2:] == ([(10, ABORT, 0)] if self.abort else
                  [(10, SHUTDOWN, 0), (10, SHUTDOWN, 3)]), "missing peer input")
        if case == "pending":
            v.require(self.acks == [(TOKEN, SHUTDOWN)] and self.load(PM+28) == SHUTDOWN,
                      "lost pending completion")
        else:
            self.acknowledge()
        self.check_file()


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, hold, slots, case in product(
            (False, True), STAGES, (0, 2), ("silent", "echo", "execute", "pending", "lost", "abort")):
        if dest and (thumb or hold != "frame" or not slots or case not in ("echo", "execute")):
            continue
        r = parked(data, packets, pixels, thumb, hold, case == "abort", slots, "native", Bridge)
        r.verify_case(case)
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "bridge-"+case, profile.TAG)
        print("PASS: power bridge", case, "thumb" if thumb else "arm", hold,
              "slots", slots, "transfers", len(r.handoffs), "pending", len(r.acks))
    print("LIMIT: the external peer, receive records, queue order and transfer replies are modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
