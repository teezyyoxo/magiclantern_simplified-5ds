# SPDX-License-Identifier: GPL-2.0-or-later
"""V32. A working property manager with the ML owner check deliberately rejected."""
from itertools import product
from pathlib import Path
import sys

import test_v10
from test_manager_passive import (BAD, Boot, FLAGS, Forced, GUI, READY, STOP_EVENT, WIN,
                                  bundle, neutral, snapshot, stock, v)
from test_manager_power import Abort, Normal, Urgent
from test_ownership_control import RegisteredLink, TOKEN
from test_registration_order import Factory
from test_v13 import EXECUTE, QUEUE, REQUEST
from test_owned_post import CHANGE, OUTCOMES, STATE_TWO
import verify_v32


class StockOnly(Forced):
    restore = True
    prepare = RegisteredLink.prepare

    def consume(self, kind, packet, steps):
        Factory.consume(self, kind, packet, steps)
        if kind == 3:
            v.require(self.timeline[3] == ("subscriber", TOKEN, 0xfe0f2c7b, 0),
                      "unexpected initial subscriber")

    def check_idle(self):
        v.require(self.load(READY) == 1 and self.load(self.s["manager_start"]) == 2 and
                  not self.load(self.s["attempted"]) and not self.load(WIN) and
                  not self.load(GUI+12) and "paint" not in self.invocations,
                  "unexpected GUI ownership")

    def check_stock(self):
        self.check_idle()
        v.require(self.load(0x4914) == TOKEN and self.load(TOKEN+4) == 0xfe0f2c7b and
                  not self.load(self.s["lifecycle"]) and not self.load(self.s["machine"])
                  and not self.releases, "unwanted subscriber replacement or window release")

    def stop(self, before, case):
        if before:
            self.install()
        Boot.start(self, test_v10.BACKGROUND)
        if not before:
            self.install()
        receive, handlers = Boot.event(self, 0, 8)
        self.drive(None, STOP_EVENT, [receive, *handlers])
        self.check_stock()
        v.require(self.abort == case.startswith("abort"), "wrong shutdown path")
        self.enqueue_stop()
        self.check_event()

        issued = self.event_ptr
        if case == "replacement":
            self.begin_cancel(0, False)
            self.reissue_normal(EXECUTE, 0, 0)
            v.require(self.load(GUI+12) == 2 and self.first == issued, "missing older stop")

        def receive_stop(queue, dst, timeout):
            self.store(dst, issued)
            return 0

        self.drive(None, STOP_EVENT, [(STOP_EVENT, (QUEUE, None, 0), receive_stop),
                                      *self.ctrl_service()])
        v.require(self.delivered and not self.fifo and self.load((EXECUTE if case == "replacement" else self.seq)+32) == 0x8000,
                  "missing stock GUI callback")
        if case == "replacement":
            self.complete_first(EXECUTE)
            v.require(self.load(GUI+12) == 1 and not self.load(EXECUTE+32) and
                      list(self.fifo) == [0] and not self.handoffs and not self.writes and
                      self.load(TOKEN+4) == 0xfe0f2c7b and not self.load(self.s["lifecycle"]),
                      "unexpected replacement result")
            return
        if self.abort:
            self.controller()
            self.finish(lost=case == "abort-lost", window_open=False)
        else:
            self.complete_first(REQUEST)
            self.post_request_change()
            self.consume(6, CHANGE, self.services(2, True))
            self.check_tx([STATE_TWO])
            self.execute(case)
        self.check_stock()
        submitted = case not in ("busy", "silent")
        v.require(self.ring() == self.frozen and not self.fifo and
                  self.handoffs == ([0x0100180f] if submitted else []) and
                  len(self.writes) == 2*int(submitted), "wrong transfer count")


class Regular(StockOnly, Normal):
    pass


class Emergency(StockOnly, Urgent):
    prepare = Abort.prepare


def main(out, rom, dest=None, *, profile=verify_v32):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    packets = stock(data[0])
    for condition, thumb, before, case in product(BAD, FLAGS, FLAGS, (*OUTCOMES, "abort", "abort-lost", "replacement")):
        if dest and (condition != "no-mask" or thumb or not before):
            continue
        abort = case.startswith("abort")

        class Run(Emergency if abort else Regular):
            point = condition
            ten_first, other_first, event_kind = True, True, 14
            seen = []

        r = Run(data, packets, thumb, int(abort), True)
        r.is_abort = abort
        r.stop(before, case)
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "stock-only-"+case, profile.TAG)
        print("OBSERVED: stock only", condition, thumb, before, case)
    print("LIMIT: the manager and its notification worked. A damaged startup word is a test input.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
