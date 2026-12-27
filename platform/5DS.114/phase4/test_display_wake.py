# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4. Pause a display wait, process registration, resume the same GUI."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC

import test_v10
from test_first_display import STAGES, Waiting
from test_power_registration import Registered, TOKEN
from test_startup_services import SCHEDULES, bundle, expected_pixels, neutral, snapshot, stock, v
from test_static import W, H
from test_gui_start import PIXELS
import verify_v21 as profile


class Wake(Registered):
    hold = None
    stopped = False

    def step(self, cpu, pc, size, data):
        if (pc == 0x1ba8 and not self.stopped and self.pending and
                self.pending[0][0] == pc and STAGES[self.index] == self.pause_at):
            self.check_stage()
            self.stopped = True
            raise Waiting
        super().step(cpu, pc, size, data)

    def during_wait(self):
        self.subscribe(oom=self.oom)

    def capture_wait(self):
        if self.capture:
            snapshot(self, test_v10.BACKGROUND, self.capture, "wake-held", self.profile.TAG)

    def drive(self, entry, stop, sequence):
        try:
            super().drive(entry, stop, sequence)
        except Waiting:
            m = self.cpu
            v.require(entry and self.stopped and m.reg_read(UC_ARM_REG_PC) == 0x1ba8 and
                      self.pending[0][0] == 0x1ba8 and not self.load(0x4914), "wrong GUI stop")
            self.saved = m.context_save()
            self.resume = 0x1ba8 | ((m.reg_read(UC_ARM_REG_CPSR) >> 5) & 1)
            self.stack = bytes(m.mem_read(test_v10.GUI_TOP-8192, 8192))
            continuation = list(self.pending)
            self.stop_at = None
            frozen = self.ring()
            surface = bytes(m.mem_read(PIXELS, 4*W*H))
            self.during_wait()
            self.check_stage()
            v.require(self.ring() == frozen and m.mem_read(PIXELS, 4*W*H) == surface,
                      "registration changed the waiting display")
            if self.pause_at == "frame":
                v.require(surface == test_v10.BACKGROUND, "unexpected early paint")
            self.capture_wait()
            # Resume at the unconsumed kernel operation with its original
            # arguments and wait callback. No loader restart or GUI re-entry.
            test_v10.Boot.drive(self, None, stop, continuation)


def main(out, rom, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, wait, oom in product((False, True), STAGES, (False, True)):
        if dest and (thumb or wait != "frame" or oom):
            continue
        r = Wake(data, packets, thumb, *SCHEDULES[0])
        r.pause_at, r.oom, r.capture, r.profile = wait, oom, dest, profile
        r.start(pixels)
        v.require(r.stopped and r.index == 3 and r.load(test_v10.READY) == 1 and
                  r.load(0x4914) == (0 if oom else TOKEN) and
                  r.cpu.mem_read(PIXELS, 4*W*H) == pixels, "GUI did not resume to Shoot")
        if dest:
            snapshot(r, pixels, dest, "wake-shoot", profile.TAG)
        print("PASS: same GUI", "thumb" if thumb else "arm", wait, "oom" if oom else "token")
    print("LIMIT: event replies and the task switch are modeled. No physical display observation.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
