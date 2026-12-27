# SPDX-License-Identifier: GPL-2.0-or-later
"""V24. Publish Canon's shutdown event on a separate stack during the first paint."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_NONE, UC_PROT_READ

import test_v10
import verify_v24 as profile
from test_paint_pause import (H, HEIGHT, PIXELS, PaintPause, SCHEDULES, W, WIDTH, WIN,
                              bundle, expected_pixels, neutral, snapshot, stock, v)
from test_static import FINISHED
from test_v10 import ALLOC, DISPLAY, FREE, GUI, MANAGER, ROOT
from test_v13 import LOG, Power, QUEUE, RECV, RING

HALF = WIDTH*HEIGHT//2
POINTS = (0, 1, WIDTH-1, WIDTH, HALF-1, HALF, HALF+1, WIDTH*HEIGHT-1)


class Active(PaintPause):
    releases = 0

    def prepare_refresh(self):
        # The interrupted GUI is already inside its handler. No extra key.
        self.slot = self.load(GUI+0x28)
        self.event_ptr = RING+self.slot*16

    def enqueue_stop(self):
        self.prepare(self.source, self.is_abort)
        Power.begin(self)
        # Power.begin holds the slot for the older stalled-display fixture.
        # Publish it now, while the original GUI dispatch is still paused.
        self.store(GUI+0x28, self.producer_slot)
        if self.busy:
            self.store(DISPLAY+0x28, 17)
        self.frozen = self.ring()
        self.event_bytes = bytes(self.cpu.mem_read(self.event_ptr, 16))
        self.protect_ring(UC_PROT_NONE)
        v.require(not self.writes and not self.handoffs and not self.fifo and
                  self.load(GUI+12) == 1 and self.load(self.seq+32) == 0x8000,
                  "early completion before returning to GUI")

    def on_pause(self):
        super().on_pause()
        v.require(self.load(MANAGER+24) == WIN and self.load(ROOT+40) == WIN and
                  not self.releases, "window inactive at paint pause")
        self.enqueue_stop()

    def release_node(self, cpu, pc, size, data):
        v.require(not self.releases and self.load(MANAGER+24) == 7 and
                  self.load(self.panel+4) == 1 and self.load(self.panel) == FINISHED,
                  "duplicate or in-paint release")
        self.releases += 1

    def watch_release(self):
        self.cpu.hook_add(UC_HOOK_CODE, self.release_node, begin=FREE, end=FREE)

    def check_event(self):
        v.require(self.load(GUI+12) == 1 and self.load(self.seq+32) == 0x8000 and
                  self.cpu.mem_read(self.event_ptr, 16) == self.event_bytes and
                  not self.delivered and not self.writes and not self.fifo and
                  self.ring() == self.frozen, "event changed or acknowledged early")

    def open_window(self, pixels, drop):
        self.watch_release()
        self.protect_ring(UC_PROT_READ)
        self.arm_store(test_v10.BACKGROUND, pixels)
        steps = [(ALLOC, (48,), WIN)]
        if self.is_abort:
            steps.append((FREE, (WIN,), 0))
        self.drive(None, RECV, self.allocator(steps))
        self.check_event()
        v.require(self.load(self.panel+4) == 1 and self.releases == int(self.abort) and
                  self.load(self.panel+8) == (0 if self.abort else WIN) and
                  self.load(ROOT+40) == (0 if self.abort else WIN) and
                  self.cpu.mem_read(PIXELS, 4*W*H) == pixels, "wrong retirement after paint")
        if self.capture:
            snapshot(self, pixels, self.capture, self.name+"-returned", self.tag)
        return False

    def ctrl_service(self):
        if self.abort:
            return super().ctrl_service()

        def enqueue(prop, zero, obj, size):
            v.require(not self.delivered and self.load(obj) == 0xfe0f2b43 and
                      self.load(obj+4) == 0x8000, "wrong suspend callback")
            self.delivered = prop, zero, obj
            return 0

        return [(LOG, (0x84, 1), 0), (0xfe513238, (0x1000014e, 0, 0x1c314, 3), enqueue)]

    def consume(self, pixels, lost):
        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        self.check_event()
        self.protect_pixels(UC_PROT_NONE)
        release = [] if self.releases else [(FREE, (WIN,), 0)]
        self.drive(None, RECV, self.allocator([(RECV, (QUEUE, None, 0), receive),
                                               *release, *self.ctrl_service()]))
        v.require(not self.load(GUI+12) and self.delivered and not self.writes and
                  not self.fifo and self.load(self.seq+32) == 0x8000 and self.releases == 1 and
                  not self.load(WIN) and not self.load(self.panel+8) and not self.load(ROOT+40) and
                  self.load(MANAGER+12) == ROOT and self.load(0x5174) == 48,
                  "event, window ownership or allocation after delivery")
        if self.abort:
            self.controller()
        else:
            # Model the normal controller's completion at the delivered callback.
            obj = self.delivered[2]
            self.call(self.load(obj), (self.load(obj+4),), 0, *self.notify(0))
        v.require(list(self.fifo) == [int(self.abort)] and not self.load(self.seq+32),
                  "missing or duplicate GUI acknowledgement")
        self.finish(lost=lost, window_open=False)
        v.require(self.handoffs == [0x0100180f] and len(self.writes) == 2 and
                  self.ring() == self.frozen and self.cpu.mem_read(PIXELS, 4*W*H) == pixels,
                  "unexpected submission or changed surface")
        if self.capture:
            snapshot(self, pixels, self.capture, self.name+"-retired", self.tag)


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, abort, count, busy, lost in product((False, True), (False, True), POINTS,
                                                  (False, True), (False, True)):
        if dest and (thumb or count != HALF or not busy or lost):
            continue
        r = Active(data, packets, thumb, *SCHEDULES[0])
        r.source, r.is_abort, r.count, r.busy = data[0], abort, count, busy
        r.capture, r.tag = dest, profile.TAG
        r.name = "paint-abort" if abort else "paint-normal"
        r.start(pixels)
        r.consume(pixels, lost)
        print("PASS: active paint", r.name, "thumb" if thumb else "arm", count,
              "busy", busy, "lost", lost, "releases", r.releases)
    print("LIMIT: simulated preemption, controller replies and file completion. Lost TX still asserts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
