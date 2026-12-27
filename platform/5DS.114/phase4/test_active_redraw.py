# SPDX-License-Identifier: GPL-2.0-or-later
"""V24 follow-up. Schedule a stop during an existing window's full or clipped redraw."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP

import test_v10
from test_active_paint import (Active, FINISHED, H, HEIGHT, MANAGER, PIXELS, ROOT, SCHEDULES,
                               W, WIDTH, WIN, bundle, expected_pixels, neutral, profile,
                               snapshot, stock, v)
from test_paint_pause import Paused, Startup, offset
from test_services import STACK, STOP
from test_static import X, Y


class Redraw(Active):
    def open_window(self, pixels, drop):
        return Startup.open_window(self, pixels, drop)

    def release_node(self, cpu, pc, size, data):
        v.require(not self.releases and self.load(MANAGER+24) == 7 and
                  self.load(self.panel+4) == 2 and self.load(self.panel) == FINISHED,
                  "unexpected redraw retirement")
        self.releases += 1

    def repaint(self, pixels, first, rows):
        # Stand in for a stock background fill, then use the real draw
        # dispatcher. Only the invalidated rows need to be restored.
        before = bytearray(pixels)
        for row in range(first, first+rows):
            i = offset(row*WIDTH)
            before[i:i+4*WIDTH] = test_v10.BACKGROUND[i:i+4*WIDTH]
        m = self.cpu
        m.mem_write(PIXELS, bytes(before))
        self.watch_release()
        self.arm_store(before, pixels)
        try:
            self.call(0xfe488877, (WIN, X, Y+first, WIDTH, rows), None, limit=self.drive_limit)
        except Paused:
            m.hook_del(self.hook)
            v.require(self.load(MANAGER+24) == WIN and self.load(self.panel+4) == 1 and
                      self.load(ROOT+40) == WIN, "not inside the repaint")
            # The independent draw fixture uses the service stack. Preserve
            # that stack separately from the GUI receive saved at startup.
            context = m.context_save()
            stack = bytes(m.mem_read(STACK-4096, 4104))
            pc = m.reg_read(UC_ARM_REG_PC) | ((m.reg_read(UC_ARM_REG_CPSR) >> 5) & 1)
            self.enqueue_stop()
            m.context_restore(context)
            m.mem_write(STACK-4096, stack)
            m.emu_start(pc, STOP, count=self.drive_limit)
        else:
            raise AssertionError("missed repaint stop")
        self.check_event()
        v.require(m.reg_read(UC_ARM_REG_PC) == STOP and m.reg_read(UC_ARM_REG_SP) == STACK and
                  self.load(MANAGER+24) == 7 and self.load(self.panel+4) == 2 and
                  self.load(ROOT+40) == WIN and not self.releases and
                  m.mem_read(PIXELS, 4*W*H) == pixels, "repaint failed to return to the owner")
        if self.capture:
            snapshot(self, pixels, self.capture, "redraw-returned", self.tag)


def main(out, rom, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, abort, busy, clipped, at in product(
            (False, True), (False, True), (False, True), (False, True), ("first", "mid", "last")):
        if dest and (thumb or not abort or not busy or not clipped or at != "mid"):
            continue
        first, rows = (24, 96) if clipped else (0, HEIGHT)
        point = {"first": 0, "mid": WIDTH*rows//2, "last": WIDTH*rows-1}[at]
        r = Redraw(data, packets, thumb, *SCHEDULES[0])
        r.source, r.is_abort, r.count, r.busy = data[0], abort, first*WIDTH+point, busy
        r.capture, r.name, r.tag = dest, "redraw", profile.TAG
        r.start(pixels)
        r.repaint(pixels, first, rows)
        r.consume(pixels, False)
        print("PASS: redraw", "thumb" if thumb else "arm", abort, busy, clipped, at)
    print("LIMIT: simulated invalidation, draw entry and task timing. No LCD observation.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
