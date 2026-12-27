# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V17. Drive the recovered GUI through real timed receives."""
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_R2

import test_v16
import verify_v17 as profile
from test_abort_resume import Recovery, snapshot
from test_gui_start import QUEUE
from test_media_return import media_return
from test_post import WAITER
from test_v10 import FREE, GUI, WIN, RW, expected_pixels, stock, words, v
from test_v12 import LOCK
from test_v13 import FM, RECV
from test_v14 import CLOCK, NODE, TIMERS
from test_v15 import base


class Deferred(Recovery):
    forward_without_timer = False
    during_free = False

    def step(self, cpu, pc, size, data):
        if self.during_free and pc == 0xfe3f4290:
            self.during_free = False
            self.store(self.stage_object+36, 0x20000)
        super().step(cpu, pc, size, data)

    def begin(self):
        super().begin()
        # The generic fixture starts with IRQs masked. Resume ordinary
        # GUI task context with IRQs enabled, as required for a receive.
        self.cpu.context_restore(self.saved)
        self.cpu.reg_write(UC_ARM_REG_CPSR, self.cpu.reg_read(UC_ARM_REG_CPSR) & ~128)
        self.saved = self.cpu.context_save()

    def check_wait(self, active):
        self.cpu.context_restore(self.saved)
        v.require(self.cpu.reg_read(UC_ARM_REG_R2) == (50 if active else 0) and
                  self.load(self.s["media_hold"]) == (self.seq if active else 0) and
                  not self.load(GUI+12) and not self.load(self.s["used"]) and
                  not self.cpu.reg_read(UC_ARM_REG_CPSR) & 128,
                  "wrong receive timeout, leaked record or interrupt mask")

    def cycle(self, *, key=None, dispatch=False, cancel=False, prior_writes=(), prior_fifo=()):
        self.check_wait(True)
        self.protect_ring(RW)
        following = []
        if key is not None:
            receive, calls = self.event(0, key)
            following = [*LOCK, *calls, *LOCK]
        if dispatch:
            following.extend(self.allocator([(FREE, (WIN,), 0), *self.ctrl_service()]))
        elif self.during_free:
            following.extend(self.allocator([(FREE, (WIN,), 0)]))

        def kernel(q, dst, flags, timeout):
            v.require(self.cpu.mem_read(timeout, 8) == words(0, 50000000),
                      "expected a bounded receive")
            self.store(CLOCK, (self.load(CLOCK)+50) & 0xffffffff)
            if key is not None:
                return receive[2](QUEUE, dst, 50)
            # A timeout must never dispatch this stale output word.
            self.store(dst, self.event_ptr)
            return -2

        # Execute the original ARM veneer, 304C timeout conversion and
        # return mapping. Substitute only the inner kernel operation.
        ranges = [(RECV, RECV+4), (0x304c, 0x30d8)]
        self.code += ranges
        self.drive(None, RECV, [(0x1b68, (QUEUE >> 1, None, 0, None), kernel), *following])
        for pair in ranges:
            self.code.remove(pair)
        self.check_wait(not dispatch and not cancel)
        v.require(self.ring() == self.frozen and bool(self.delivered) == dispatch and
                  tuple(self.fifo) == prior_fifo and tuple(self.writes) == prior_writes,
                  "spurious completion or display activity")

    def start_hold(self, pixels, waits):
        self.display_back(pixels, "pending", waits)
        self.receive_abort(False)
        self.check_wait(True)
        v.require(self.load(FM+0x208) == 1 and self.media and self.load(self.seq+32) == 0x8000,
                  "file manager did not outlast display recovery")

    def complete(self, lost=False):
        self.controller()
        v.require(list(self.fifo) == [1] and not self.load(self.seq+32) and not self.load(WIN),
                  "wrong controller reply")
        self.finish(lost=lost, window_open=False)
        v.require(len(self.writes) == 2 and self.handoffs == [0x0100180f], "wrong TX count")

    def removed_timer(self, pixels, early):
        if early:
            self.case = "removed"
            self.store(CLOCK, self.load(CLOCK)+400)
            self.remove_timer()
        self.display_back(pixels, "removed")
        if not early:
            self.remove_timer()
        self.receive_abort(False)
        self.check_wait(False)
        self.resume_timer(*self.notify(1), (0xfe3f3e0c, (0x8c, 22), 0),
                          LOCK[0], (0xfe3f3daa, (0x99,), 0))
        self.finish()
        print("PASS: timer removed", "before" if early else "after",
              "first observation, no CtrlSrv post, one timer exit")

    def invalidate(self, pixels, case):
        self.start_hold(pixels, 9)
        self.cycle()
        faults = {
            "task": (WAITER+0x40, 0x20009),
            "queue": (self.stage_object+36, 0x20000),
            "woken": (WAITER+72, 0),
            "file manager": (0x50b0, 0),
            "service": (FM+4, 0x218),
            "flag": (FM+0x208, 2),
            "callback": (0x20800, 0),
            "mode": (0x20808, self.load(0x20808) ^ 1),
            "other sequence": (0x4910, 0),
            "blocked sender": (self.stage_object+12, 0x10001),
            "timer list": (TIMERS+4, 1),
        }
        if case == "during free":
            media_return(self)
            self.during_free = True
        elif case == "timer":
            self.store(TIMERS, NODE)
            self.store(TIMERS+4, NODE)
            self.store(NODE, TIMERS)
            self.store(NODE+4, TIMERS)
            self.store(NODE+24, 0xfe0f2a81)
        else:
            address, value = faults[case]
            v.require(self.load(address) != value, "no-op fault " + case)
            self.store(*faults[case])
        if case in ("task", "queue", "woken", "other sequence"):
            self.cpu.mem_protect(self.seq, 4096, UC_PROT_NONE)
        self.cycle(cancel=True)
        v.require(not self.during_free and bool(self.load(WIN)) == (case != "during free"),
                  "wrong window disposition")
        print("PASS: pending abort invalidated by", case)


def matrix(out, rom_path, dest=None, *, profile=profile):
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    packets = stock(rom)
    pixels = expected_pixels(core, symbols)

    def new(media=True):
        r = Deferred(rom, core, symbols, packets)
        r.start(pixels)
        r.prepare(rom, True)
        r.use_timer = True
        r.overdue_media = media
        r.begin()
        return r

    for early in (False, True):
        r = new(False)
        r.removed_timer(pixels, early)
        if dest and early:
            snapshot(r, pixels, dest, "early-timer", profile.TAG)
    for waits in ((20,) if dest else (2, 9, 20, 33)):
        for delay in ((3,) if dest else (0, 1, 3, 24, 65)):
            r = new()
            r.start_hold(pixels, waits)
            for i in range(delay):
                r.cycle(key=3 if i == 1 else None)
            if dest:
                snapshot(r, pixels, dest, "waiting", profile.TAG)
            media_return(r)
            r.cycle(dispatch=True)
            r.complete()
            if dest:
                snapshot(r, pixels, dest, "resumed", profile.TAG)
            print("PASS: display wait", waits, "media delay", delay, "one transfer and exit")
    if dest:
        return
    print("LIMIT: without a timer or observed busy-to-idle media transition, no handoff")

    for case in ("task", "queue", "woken", "file manager", "service", "flag", "callback",
                 "mode", "other sequence", "blocked sender", "timer list", "timer", "during free"):
        new().invalidate(pixels, case)

    r = new()
    r.start_hold(pixels, 20)
    r.store(CLOCK, 0xffffff00)
    for i in range(128):
        r.cycle(key=4 if i % 8 == 0 else None)
    v.require(r.load(CLOCK) < 10000 and r.load(WIN) and r.media and
              r.load(r.seq+32) == 0x8000, "missing media mistaken for completion")
    print("LIMIT: 128 receives, clock wrap, 16 keys, no media return or transfer")
    media_return(r)
    r.cycle(dispatch=True)
    r.complete(lost=True)
    print("LIMIT: lost TX interrupt after recovery, sender termination requested once")


def main(out, rom_path, dest=None, *, profile=profile):
    test_v16.main(out, rom_path, dest, profile=profile, replay=Deferred, recovery_pending=False)
    matrix(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
