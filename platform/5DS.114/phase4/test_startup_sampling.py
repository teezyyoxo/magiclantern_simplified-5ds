# SPDX-License-Identifier: GPL-2.0-or-later
"""V42. Check sampling cadence and separate busy/ready messages from counts."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3

from test_startup_inventory import BUSY, CACHE, COUNT, HELPERS, Publisher, Sampled, inventory
from test_startup_resource import DEBUG, EVENT, FIELD, FLAGS, MSG, OBJECT, PEER, SLOT, TRACE, words
from test_startup_triggers import Triggers, bundle, expected_pixels, stock, v, verify_v33


class Sampling(Publisher):
    def run_request(self):
        inventory(self)
        self.pending, self.stop_at = deque(), None
        self.values, self.status = [], []
        self.store(FIELD, 0)
        with self.allow(*COUNT, *HELPERS):
            # Empty the pool before the first observation. Zero is also
            # the initial cached count, so the first check is silent.
            for index in range(6):
                self.checkout(index)
            v.require(not self.values and not self.update(0), "initial zero")
            for index in reversed(range(6)):
                self.release(index)
            six = self.update(6)
            # Leave and return to the saved value between observations.
            self.checkout(0)
            self.release(0)
            v.require(not self.update(6), "transient checkout reported")
            self.checkout(0)
            five = self.update(5)
            v.require(not self.update(5), "unchanged count repeated")
            self.release(0)
            again = self.update(6)
            # A failed attempt still changes the comparison value.
            self.checkout(0)
            self.update(5, decline=True)
            self.release(0)
            self.checkout(0)
            v.require(not self.update(5), "unchanged count after round trip")
        v.require(self.values == [0x36, 0x35, 0x36, 0x35] and six == again and five != six
                  and self.status == [0, 0, 0, 5] and self.load(CACHE) == 5
                  and len(self.transmit) == 12, "sampling history")
        raise Sampled(six)


# Supplied busy/ready values correspond to the local pool flag and its clearance.
STATUS = {10: (0x2009, 0x2000000, 0xfe1417d3), 11: (0x200a, 0, 0xfe1416cd)}


class Status(Triggers):
    accepted, cycle, prior_input = False, False, False
    source_order, schedule = "after", "declined"

    def step(self, cpu, pc, size, data):
        if pc == 0xfe40f7d6 and cpu.reg_read(UC_ARM_REG_R1) in STATUS:
            event = self.events_in[self.visits]
            v.require(self.line is None and cpu.reg_read(UC_ARM_REG_R0) == OBJECT
                      and cpu.reg_read(UC_ARM_REG_R1) == event
                      and cpu.reg_read(UC_ARM_REG_R2) == (STATUS[event][1] | 0x800)
                      and not cpu.reg_read(UC_ARM_REG_R3), "status envelope")
            self.visits += 1
            return
        super().step(cpu, pc, size, data)

    def prepare(self, first_side, second_side):
        event = self.events_in[self.visits]
        if event not in STATUS:
            return super().prepare(first_side, second_side)
        self.actions_seen, self.poll_results = [], []
        self.processing = True
        calls = [(0x1284, (MSG+16*self.visits,), 0), TRACE, BUSY]
        if event == 10:
            calls.append(BUSY)
        calls.append(TRACE)
        return deque(calls), [STATUS[event][2]]

    def client(self):
        self.process()
        self.code.append((0xfe41467c, 0xfe4146fc))
        # The worker reads a diagnostic word at argument + 8 before
        # logging. Supply a zero page for the modeled busy flag.
        self.cpu.mem_map(0x2000000, 4096, UC_PROT_READ)
        previous = self.load(SLOT+28)
        for event, (key, value, _) in STATUS.items():
            self.cpu.mem_write(PEER-4, words(PEER-16, value))
            self.events_in.append(event)
            self.send_resource(self.load(0xfe0efb34), (0, key, PEER, 4), None, DEBUG,
                               (0x1284, (PEER-16,), 0), BUSY, self.allocation())
            self.process()
            self.pending_check()
            v.require(self.load(SLOT+28) == previous and not self.selectors
                      and self.load(OBJECT+0x1f4) == value
                      and self.load(OBJECT+0x1f0) == (0x800 if event == 10 else 0)
                      and self.load(self.load(OBJECT+12)) == (0xd0002 if event == 10 else 0xc0003),
                      "busy or ready action")
        self.receive_words(self.packet, 0x36, self.posted, None, range(4))
        self.samples_seen.append(0x36)
        self.events_in.append(EVENT)
        self.posted += 1
        self.process()

    def revisit(self):
        self.expire(False)
        self.verify_transport()
        v.require(self.events_in == [28, 10, 11, 29] and self.visits == self.posted == 4
                  and self.reads == [6] and self.counts == [8] and self.gates == [1]
                  and self.skipped == self.replies == 1 and self.sent == [0, 1]
                  and self.posts == [1] and not self.depth(), "status control")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        try:
            Sampling(data, packets, thumb, pool, ten, kind, "last").finish_start(pixels)
        except Sampled as done:
            captured = done.args[0]
        else:
            raise AssertionError("incomplete sender")

        class Probe(Status):
            packet = captured

        Probe(data, packets, thumb, pool, ten, kind, "first").finish_start(pixels)
        runs += 1
        print("PASS:", pool, thumb, ten, kind, "sampling and status controls")
    v.require(runs == 16, "control coverage")
    print("PASS: 16 isolated senders and 16 starts with separate busy and ready events")
    print("LIMIT: sender calls and status inputs supplied. No secondary processor executed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
