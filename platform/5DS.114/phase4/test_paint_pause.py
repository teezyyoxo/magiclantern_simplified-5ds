# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Pause the working GUI at one pixel and continue the same dispatch."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_CPSR

import test_v10
import verify_v23 as baseline
from test_static import H, W, HEIGHT, WIDTH, X, Y, OPEN
from test_v10 import GUI_TOP, PIXELS, WIN
from test_v18 import SCHEDULES, Startup, bundle, expected_pixels, neutral, snapshot, stock, v


class Paused(Exception):
    """The simulator reached the selected store."""


def offset(index):
    row, col = divmod(index, WIDTH)
    return 4*((Y+row)*W + X+col)


class PaintPause(Startup):
    count = WIDTH*HEIGHT//2
    capture = None

    def pause_store(self, cpu, access, addr, size, value, unused):
        n = offset(self.count)
        v.require(addr == PIXELS+n and size == 4, "wrong paint stop")
        # The bytes used for comparison are independent of the screenshot.
        # snapshot reads back the real emulated RAM at the store boundary.
        self.partial = self.after[:n] + self.before[n:]
        v.require(cpu.mem_read(PIXELS, 4*W*H) == self.partial, "unexpected partial surface")
        if self.capture:
            snapshot(self, self.partial, self.capture, self.name+"-partial", self.tag)
        raise Paused

    def arm_store(self, before, after):
        self.before, self.after = before, after
        address = PIXELS+offset(self.count)
        self.hook = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.pause_store, begin=address, end=address)

    def on_pause(self):
        v.require(self.load(self.panel) == OPEN and self.load(self.panel+8) == WIN and
                  not self.load(self.panel+4), "not inside first paint")

    def drive(self, entry, stop, sequence):
        try:
            super().drive(entry, stop, sequence)
        except Paused:
            cpu = self.cpu
            cpu.hook_del(self.hook)
            self.saved = cpu.context_save()
            self.stack = bytes(cpu.mem_read(GUI_TOP-8192, 8192))
            self.resume = cpu.reg_read(UC_ARM_REG_PC) | ((cpu.reg_read(UC_ARM_REG_CPSR) >> 5) & 1)
            continuation = list(self.pending)
            self.stop_at = None
            self.on_pause()
            super().drive(None, stop, continuation)

    def open_window(self, pixels, drop):
        self.arm_store(test_v10.BACKGROUND, pixels)
        result = super().open_window(pixels, drop)
        v.require(hasattr(self, "partial"), "missed paint stop")
        return result


def main(out, rom, dest=None):
    if dest:
        neutral()
    data = bundle(out, rom, baseline)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb in (False, True):
        r = PaintPause(data, packets, thumb, *SCHEDULES[0])
        r.capture, r.name, r.tag = dest if not thumb else None, "paint", baseline.TAG
        r.start(pixels)
        if r.capture:
            snapshot(r, pixels, dest, "paint-complete", r.tag)
        print("PASS: V23 mid-paint pause and completion", "thumb" if thumb else "arm")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
