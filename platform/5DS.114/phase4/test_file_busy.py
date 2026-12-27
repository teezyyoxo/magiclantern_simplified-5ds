# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Observe file service state through early power events."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

import test_v10
from test_first_display import Waiting
from test_registered_shutdown import PowerEvent
from test_startup_services import (FM, SEQ, SCHEDULES, bundle, expected_pixels, neutral,
                                   snapshot, stock, v)
import verify_v20 as profile

BUSY, MODE = FM + 0x208, FM + 0x210
FLAGS = (FM + 0xcc, FM + 0x138, FM + 0x1a4)


class Trace(PowerEvent):
    def file_setup(self):
        self.changes = []
        self.callbacks = []
        for addr in (BUSY, MODE):
            self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.change_word, begin=addr, end=addr+3)
        for pc in (0xfe0f2a26, 0xfe0f2a9c):
            self.cpu.hook_add(UC_HOOK_CODE, self.observe_callback, begin=pc, end=pc)
        return super().file_setup()

    def change_word(self, cpu, access, addr, size, value, unused):
        v.require(size == 4 and addr in (BUSY, MODE), "unexpected file state store")
        self.changes.append((cpu.reg_read(UC_ARM_REG_PC), addr, value))

    def observe_callback(self, cpu, pc, size, unused):
        # The callback is shared across stages. Record the pending mask.
        self.callbacks.append((pc, self.load(self.seq+32), self.load(BUSY)))

    def setup_power(self, rom, abort):
        self.active = self.silent = False
        super().setup_power(rom, abort)
        self.active = bool(self.slots) and not self.skip
        for i, addr in enumerate(FLAGS):
            self.store(addr, (self.slots >> i) & 1)
        self.store(FM+0x50, int(self.skip))
        v.require(self.changes == [(0xfe5a7f4e, BUSY, 0), (0xfe5a7f54, MODE, 0)],
                  "file object initialization changed")

    def suspend(self):
        services = super().suspend()
        if self.active:
            per_slot = []
            for i in range(3):
                if self.slots & (1 << i):
                    per_slot += [(0xfe3f4ffa, (i+1,), 0),
                                 (0xfe46eb1e, (i+1, 6 if self.abort else 3), 0)]
            services[1:3] = per_slot
        return services

    def check_file(self):
        self.check_service()
        v.require(self.load(SEQ+32) == 0x209000 and self.handoffs == [0x0100180f] and
                  len(self.writes) == 2 and self.ring() == self.frozen, "termination sequence")
        self.check_stage()

    def check_service(self):
        expected = [(0xfe5a7f4e, BUSY, 0), (0xfe5a7f54, MODE, 0),
                    (0xfe5a82aa, MODE, int(self.abort)), (0xfe5a82ae, BUSY, 1)]
        if self.active:
            expected.append((0xfe31d76c, BUSY, 0))
        callback = 0xfe0f2a9c if self.abort else 0xfe0f2a26
        stages = ([(0x80, 1), (0x8000, int(not self.active))] if self.abort else
                  [(0x10000, 0), (0x4000, 0), (0x80, 1)])
        v.require(self.changes == expected and self.load(BUSY) == int(not self.active) and
                  self.callbacks == [(callback, mask, flag) for mask, flag in stages],
                  "busy lifetime or callback order")


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, abort, slots, skip in product((False, True), (False, True), range(8), (False, True)):
        if dest and (thumb or not abort or slots != 7):
            continue
        r = Trace(data, packets, thumb, *SCHEDULES[0])
        r.hold, r.slots, r.skip = "frame", slots, skip
        try:
            r.start(pixels)
        except Waiting:
            v.require(r.index == 2, "wrong display wait")
        else:
            raise AssertionError("display advanced")
        r.subscribe()
        r.prepare(data[0], abort)
        r.direct()
        r.finish(window_open=False)
        r.check_file()
        if dest:
            snapshot(r, test_v10.BACKGROUND, dest, "busy-inline" if skip else "busy-worker",
                     profile.TAG)
        print("PASS: busy trace", "thumb" if thumb else "arm", "abort" if abort else "normal",
              "slots", slots, "skip", int(skip), "worker clear" if r.active else "inline retained")
    print("LIMIT: observation ends at sequencer exit. No inference about pending storage writes.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
