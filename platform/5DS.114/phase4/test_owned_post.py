# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Run the real normal stop post, then the request and execute tasks."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0
import test_post as post
from test_ownership import (Owned, NEXT, LOG, REQUEST, GUI, bundle, expected_pixels,
                            neutral, snapshot, stock, v, verify_v29)
from test_sender_followup import ADAPTER, BEGIN, BUSY, CHANGE, EXECUTE, INFO, STATE_TWO
from test_v12 import LOCK

ORDERS = ("normal", "queued", "controller", "reverse")
OUTCOMES = ("silent", "busy", "execute", "lost")


class Continued(Owned):
    def actual_post(self, number, waiting):
        q = post.fixture(self, NEXT, self.q, 0x15 if waiting else None)
        extra = post.KERNEL[:8]
        self.code.extend(extra)
        count = []

        def entering(cpu, pc, size, unused):
            v.require(cpu.reg_read(UC_ARM_REG_R0) == self.q and post.depth(self, NEXT) == 1 and
                      not self.load(REQUEST+32) and not self.load(self.base+8) and not count,
                      "unclaimed or repeated task post")
            count.append("post")

        def switch(*args):
            v.require(count == ["post"] and not post.depth(self, NEXT) and
                      self.load(post.CURRENT) == post.WAITER and self.load(post.DEST) == 0,
                      "premature scheduler switch")
            count.append("resume")
            self.store(post.CURRENT, NEXT)
            return 0

        swap = [(post.SWITCH, (post.WAITER+80, 0, NEXT+80), switch)] if waiting else []
        hook = self.cpu.hook_add(UC_HOOK_CODE, entering, begin=post.POST, end=post.POST)
        service = (0xfe480740, (0,), 0)
        self.delivered = self.messages.pop(number)
        self.route_controller([service, (LOG, (0x83, 3), 0), service,
                               (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK, *swap])
        self.cpu.hook_del(hook)
        for span in extra:
            self.code.remove(span)
        v.require(count == (["post", "resume"] if waiting else ["post"]) and
                  not post.depth(self, NEXT) and self.load(post.DEST) == 0 and
                  self.load(q+16) == (10 if waiting else 0x1000a) and
                  not self.load(self.delivered[2]+4), "wrong queue result")
        # The task fixture consumes exactly the word written by the kernel.
        self.fifo.append(self.load(post.DEST))

    def continue_request(self, order, waiting):
        self.first = self.event_ptr
        number = 1
        if order != "normal":
            number = 2
            if order != "queued":
                self.dispatch_stop(self.first, 1)
            self.begin_cancel(0, False)
            self.reissue_normal(REQUEST, 0, 0)
            if order == "queued":
                self.dispatch_stop(self.first, None)
            elif order == "controller":
                self.reply(1, False)
        self.dispatch_stop(self.event_ptr, number)
        v.require(not self.fifo and self.load(REQUEST+32) == 0x8000, "early advance")
        self.actual_post(number, waiting)
        if order == "reverse":
            self.reply(1, False)
        v.require(not self.messages and list(self.fifo) == [0] and not self.load(GUI+12),
                  "extra stage before request")
        self.post_request_change()
        self.consume(6, CHANGE, self.services(2, True))
        self.check_tx([STATE_TWO])

    def execute(self, case):
        if case == "silent":
            return
        self.incoming(3, [BEGIN, INFO, *self.create(EXECUTE), *self.notify(0)])
        self.pause([*self.stage(0), ADAPTER, *self.notify(1), *self.stage(1), *self.suspend()], 0x80)
        v.require(self.media and self.load(BUSY) == 1 and self.load(EXECUTE+32) == 0x80 and
                  not self.handoffs and not self.writes, "media hold bypassed")
        if case != "busy":
            self.media_done()
            self.finish_transfer(case == "lost", False)
            self.check_service()


def main(out, rom, dest=None, *, profile=verify_v29):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for order, case, waiting, thumb in product(ORDERS, OUTCOMES, (False, True), (False, True)):
        if dest and (thumb or not waiting or order not in ("normal", "reverse")):
            continue
        r = Continued(data, packets, thumb, 0, True)
        r.begin_test(pixels)
        r.continue_request(order, waiting)
        r.execute(case)
        submitted = case in ("execute", "lost")
        v.require(r.handoffs == ([0x0100180f] if submitted else []) and
                  len(r.writes) == 2*int(submitted) and not r.fifo and r.releases == 1 and
                  r.ring() == r.frozen and not r.load(r.base+8), "unexpected shutdown state")
        if dest:
            snapshot(r, pixels, dest, f"post-{order}-{case}", profile.TAG)
        print("PASS: kernel post", order, case, waiting, thumb, "commands", len(r.handoffs))
    print("LIMIT: execution and media completion are simulated. Lost transfer still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
