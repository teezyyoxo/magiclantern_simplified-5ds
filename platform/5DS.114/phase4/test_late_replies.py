# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V15 controls. Resume the controller or media callback after timer expiry."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC

from test_abort_lifetime import RetiredRead
from test_v13 import MUTEX
from test_v15 import Scheduled, LOG, base, profile, expected_pixels, stock, v


class Replies(Scheduled):
    delivered = None

    def ctrl_service(self):
        if not self.abort:
            return super().ctrl_service()

        def enqueue(prop, zero, obj, size):
            v.require(self.delivered is None and self.load(obj) == 0xfe0f2a9d and
                      self.load(obj+4) == 0x8000, "wrong abort object")
            self.delivered = prop, zero, obj
            return 0

        return [(LOG, (0x84, 1), 0), (0xfe513238, (0x1000014f, 0, 0x20800, 3), enqueue)]

    def controller(self):
        self.route_controller(self.notify(1))

    def route_controller(self, steps):
        # Route the captured notification through CtrlSrv and the idle
        # handler. Model only the services including display-off returning.
        self.code += [(0xfe61b1a2, 0xfe61b1d8), (0xfe61b2bc, 0xfe61b306),
                      (0xfe61aef0, 0xfe61af20), (0xfe61b458, 0xfe61b480),
                      (0xfe6dd796, 0xfe6dd808), (0xfe6ddc0c, 0xfe6ddc1c),
                      (0xfe6ddd16, 0xfe6ddd18), (0xfe6ddf78, 0xfe6ddf80),
                      (0xfe6de078, 0xfe6de07a), (0xfe6de0ba, 0xfe6de0c4),
                      (0xfe6e2c86, 0xfe6e2cb0), (0xfe6e327c, 0xfe6e3286)]
        v.require(self.delivered is not None, "no CtrlSrv message")
        self.dispatch_controller([(0x1b48, (MUTEX >> 1, 0), 0),
                  (0xfe48688c, (self.delivered[0],), 0), (LOG, (0x83, 3), 0),
                  (0xfe462600, (), 0), (0xfe6dd45c, (), 0),
                  *steps, (0x1b40, (MUTEX >> 1,), 0)])

    def dispatch_controller(self, services):
        self.call(0xfe61b1a3, self.delivered, 0, *services)

    def late_read(self, participant):
        v.require(self.load(0x4910) == self.seq and len(self.writes) == 2,
                  "expected completed abort before late callback")
        def trap(cpu, access, addr, size, value, data):
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fd004 and
                      addr == self.seq+4 and size == 4, "different retired read")
            raise RetiredRead

        self.cpu.hook_add(UC_HOOK_MEM_READ, trap, begin=self.seq, end=self.seq+35)
        try:
            if participant == "media":
                callback, bit = self.media
                v.require(bit == 0x80 and callback == 0xfe0f2a9d, "media callback")
                self.call(callback, (bit,), None)
            else:
                self.controller()
        except RetiredRead:
            v.require(len(self.writes) == 2 and not self.fifo, "duplicate transmission")
            print("LIMIT: V15 late", participant, "read retired state at FE0FD004")
            return
        raise AssertionError("expected a read after modeled free")


def run(out, rom_path):
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    pixels = expected_pixels(core, symbols)
    packets = stock(rom)
    for participant in ("controller", "media"):
        r = Replies(rom, core, symbols, packets)
        r.start(pixels)
        r.prepare(rom, True)
        r.use_timer = True
        r.overdue_media = participant == "media"
        r.begin()
        r.stall(pixels, "timeout", "media" if r.overdue_media else "delayed")
        if r.overdue_media:
            r.controller()
            v.require(r.media is not None and not r.load(0xd2d0), "missing controller return")
            r.finish()
        else:
            r.late_tick()
        r.late_read(participant)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
