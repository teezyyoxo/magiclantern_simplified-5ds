# SPDX-License-Identifier: GPL-2.0-or-later
"""V39. Can independent traffic finish an early resource notification?"""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3

from test_startup_queue import SEQ
from test_startup_services import FM
from test_startup_resource import (DEBUG, FIELD, FLAGS, LOG, MSG, OBJECT, PEER, Resources, TRACE,
                                   bundle, expected_pixels, stock, v, verify_v33, words)

OUTPUT = 0xd20b0810
ALTERNATES = [(0xfe41467c, 0xfe4146fc), (0xfe1416cc, 0xfe1418d4), (0xfe19e6f4, 0xfe19e702)]
ACTIONS = {10: 0xfe1417d3, 11: 0xfe1416cd}
REPORT = (LOG, (0x44, 3), 0)


class Reentry(Resources):
    source_order = "after"
    schedule = "early"

    def file_setup(self):
        steps = super().file_setup()
        # Execute the stage-one registration of the same sender that the
        # positive control invoked explicitly during stage zero.
        self.code.append((0xfe5ac3bc, 0xfe5ac426))
        i = next(i for i, step in enumerate(steps) if step[0] == 0xfe5ac3bc)
        steps[i:i+1] = [(LOG, (0x24, 1), 0), (0xfe3f44e0, (None, 0), 0),
                        (0xfe3f4480, (None,), 0)]
        return steps

    def advance(self, index, services):
        super().advance(index, services)
        if index == 1:
            v.require(self.load(0x50b0) == FM and self.load(FM+0xa0) == 0xfe413905,
                      "second side sender was not registered in stage one")

    def step(self, cpu, pc, size, data):
        if pc == 0xfe5ac3bc:
            v.require(self.received == [0, 1] and self.load(0x50b0) == FM
                      and not self.load(FM+0xa0) and cpu.reg_read(UC_ARM_REG_R0) == 0xfe413905,
                      "wrong sender or stage")
        if pc == 0xfe40f7d6 and cpu.reg_read(UC_ARM_REG_R1) in ACTIONS:
            event = cpu.reg_read(UC_ARM_REG_R1)
            v.require(self.line is None and event == self.events_in[self.visits] and
                      cpu.reg_read(UC_ARM_REG_R0) == OBJECT and cpu.reg_read(UC_ARM_REG_R2) == 0x800
                      and not cpu.reg_read(UC_ARM_REG_R3), "alternate event")
            self.visits += 1
            return
        super().step(cpu, pc, size, data)

    def prepare(self, first_side, second_side):
        event = self.events_in[self.visits]
        if event not in ACTIONS:
            return super().prepare(first_side, second_side)
        self.processing = True
        self.actions_seen, self.poll_results = [], []
        calls = deque([(0x1284, (MSG+16*self.visits,), 0), TRACE, REPORT])
        if event == 10:
            calls.append(REPORT)
        calls.append(TRACE)
        return calls, [ACTIONS[event]]

    def observe_pin(self, cpu, access, addr, size, value, unused):
        v.require(size == 4 and addr == OUTPUT, "unexpected output width")
        self.writes.append(value)

    def alternate(self, event):
        # Both registered peer callbacks receive a supplied zero word.
        self.cpu.mem_write(PEER-4, words(PEER-16, 0))
        self.events_in.append(event)
        with self.allow(*ALTERNATES):
            self.send_resource(self.load(0xfe0efb34), (0, 0x2009 if event == 10 else 0x200a, PEER, 4),
                               None, DEBUG, (0x1284, (PEER-16,), 0), REPORT, self.allocation())
        self.expect_pending()
        v.require(self.writes[-1] == (0xd0002 if event == 10 else 0xc0003),
                  "wrong simulated output")

    def expect_pending(self):
        self.check_sleep()
        v.require(self.load(FIELD) == 0xfe0f15bd and self.load(SEQ+32) == 0x200 and not self.posts
                  and self.sent == [0] and self.gates == [0] and self.exits == 1
                  and self.selectors == [0xfe1442d7] and not self.load(0x5cb0)
                  and not self.load(0x50b0) and not self.load(0x44c0), "unexpected recovery")

    def client(self):
        self.writes = []
        v.require(self.load(OBJECT+12) == OUTPUT and self.load(SEQ+32) == 0x200,
                  "expected only the resource completion outstanding")
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.observe_pin, begin=OUTPUT, end=OUTPUT+3)
        self.process()
        self.process()
        self.sleep_worker()
        self.expire(False)
        self.expect_pending()
        # Continue after the quiet expiry. The interrupt source is supplied.
        with self.ticking():
            while self.ticks < self.window:
                self.pulse()
                self.expect_pending()
        v.require(not self.writes and not self.delivered, "unsolicited worker activity")
        for event in self.alternates:
            self.alternate(event)
        self.side(True)
        self.expect_pending()
        v.require(len(self.writes) == 2 and self.delivered == 3, "alternate traffic")
        # Counterfactual only. The file service that normally installs this
        # sender does not yet exist. Supply no further event 29.
        self.side(False)
        v.require(self.delivered == 4 and self.gates == [0, 1] and self.selectors ==
                  [0xfe1442d7, 0xfe14644f] and not self.load(FIELD) and self.posts == [1],
                  "second side did not finish the resource callback")

    def revisit(self):
        self.expire(False)
        self.check_sleep()
        v.require(self.expiries == [110, self.window*10+110] and self.visits == self.posted == 6
                  and self.delivered == 4 and self.posts == [1], "unexpected additional wake")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = total = 0
    for pool, thumb, ten, kind, pair in product(FLAGS, FLAGS, FLAGS, (0, 14), ((10, 11), (11, 10))):
        class Probe(Reentry):
            alternates = pair
            window = 2500 if runs == 0 else 110

        r = Probe(data, packets, thumb, pool, ten, kind, "first")
        r.finish_start(pixels)
        total += r.window
        runs += 1
        print("PASS:", pool, thumb, ten, kind, pair, r.window, "ticks before external traffic")
    v.require((runs, total) == (32, 5910), "reentry coverage")
    print("PASS: 32 waits, 5910 quiet ticks, 96 wakes without progress, 32 forced completions")
    print("PASS: all 32 file-service registrations followed stage-one delivery")
    print("LIMIT: supplied early arrival and side requests. No hardware watchdog or reset modeled.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
