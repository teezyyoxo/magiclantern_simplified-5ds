# SPDX-License-Identifier: GPL-2.0-or-later
"""V25. Track the first GUI notification into the idle controller after cancellation."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_NONE
from unicorn.arm_const import UC_ARM_REG_R0

import verify_v25
from test_cancel_paint import (BEGIN, FREE, GUI, H, HALF, IDLE, INFO, LOG, PIXELS, QUEUE,
                               RECV, ROOT, SCHEDULES, W, WIN, CancelPaint, bundle,
                               expected_pixels, neutral, power_state, snapshot, stock, v)
from test_v13 import EXECUTE, REQUEST

# Each case has an independent GUI. The replacement may reuse the same
# synthetic allocator result or obtain a different state page and queue.
CASES = ("live", "canceled", "in-flight", "before-gui", "before-controller", "after-gui")
REPLACE = CASES[3:]


class NoOwner(Exception):
    """Observation boundary. Never run a completion without a request."""


class Controller(CancelPaint):
    def reissue(self, address):
        before = self.load(GUI+12)
        v.require(power_state(self) == IDLE and not self.fifo, "expected cancellation")
        self.prepare_refresh()
        self.call(0xfe0f2b4d, (0,), 1, BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                  *self.create(address), *self.producer())
        v.require(self.event_ptr != self.first and self.load(GUI+12) == before+1 and
                  power_state(self) == (address, 0, 0, 1) and self.load(address+32) == 0x8000 and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  self.cpu.mem_read(self.first, 16) == self.event_bytes,
                  "expected two distinct slots with equal stop records")

    def deliver_first(self):
        depth = self.load(GUI+12)

        def receive(q, dst, timeout):
            self.store(dst, self.first)
            return 0

        self.protect_pixels(UC_PROT_NONE)
        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive),
                                               (FREE, (WIN,), 0), *self.ctrl_service()]))
        v.require(self.delivered == (0x1000014e, 0, 0x1c314) and self.load(GUI+12) == depth-1
                  and self.releases == 1 and not self.load(WIN) and not self.load(ROOT+40)
                  and not self.load(self.panel+8) and not self.fifo, "wrong first delivery")

    def complete_first(self, owner):
        obj = self.delivered[2]
        address = self.load(obj) & ~1
        seen = []

        def entering(cpu, pc, size, unused):
            seen.append(power_state(self))
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 0x8000 and not self.fifo and
                      seen == [(owner, 0, 0, int(bool(owner)))], "unexpected completion owner")
            if not owner:
                raise NoOwner

        hook = self.cpu.hook_add(UC_HOOK_CODE, entering, begin=address, end=address)
        # Exercise the normal idle route. The two service calls, like
        # display-off in the abort controls, are modeled as returning.
        self.code += [(0xfe6e2c44, 0xfe6e2c86)]
        service = (0xfe480740, (0,), 0)
        try:
            self.route_controller([service, (LOG, (0x83, 3), 0), service,
                                   *(self.notify(0) if owner else [])])
        except NoOwner:
            v.require(not owner and not self.fifo, "unexpected ownerless callback")
        else:
            v.require(owner and list(self.fifo) == [0] and not self.load(owner+32),
                      "wrong normal stage")
        finally:
            self.cpu.hook_del(hook)
        v.require(len(seen) == 1, "missed controller callback")

    def check(self, pixels, case, allocation):
        self.first = self.event_ptr
        if case == "before-gui":
            self.reissue(allocation)
        self.deliver_first()
        if case in ("in-flight", "after-gui"):
            self.cancel_request(queued=0)
        if case in ("before-controller", "after-gui"):
            self.reissue(allocation)
        owner = allocation if case in REPLACE else REQUEST if case == "live" else 0
        self.complete_first(owner)
        v.require(self.load(GUI+12) == int(case in REPLACE) and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  not self.writes and not self.handoffs and self.ring() == self.frozen and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "unexpected command or GUI change")
        if self.dest:
            snapshot(self, pixels, self.dest, "controller-"+case, self.tag)


def main(out, rom, dest=None, *, profile=verify_v25):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, busy, point, case in product((False, True), (False, True),
                                            (0, HALF, 2*HALF-1), CASES):
        for address in ((EXECUTE, REQUEST) if case in REPLACE else (REQUEST,)):
            if dest and (thumb or not busy or point != HALF or (case in REPLACE and address == REQUEST)):
                continue
            r = Controller(data, packets, thumb, *SCHEDULES[0])
            r.source, r.is_abort, r.count, r.busy = data[0], False, point, busy
            r.during = case in ("canceled", "before-gui", "before-controller")
            r.capture, r.dest, r.tag = None, dest, profile.TAG
            r.start(pixels)
            r.check(pixels, case, address)
            print("OBSERVED: controller", case, "thumb" if thumb else "arm", point, busy, hex(address))
    print("LIMIT: synthetic ordering, service returns and allocation. Stop at first callback or stage.")
    print("LIMIT: a canceled notification can reach a replacement. No second command attempted.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
