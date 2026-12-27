# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V16. Keep a published abort queued while the display is silent."""
from pathlib import Path
import sys

from unicorn import UC_PROT_NONE, UC_PROT_READ

import test_v15
import verify_v16 as profile
from test_gui_start import QUEUE
from test_media_return import MediaReplies, media_return
from test_post import WAITER
from test_static import DIRTY
from test_v10 import DISPLAY, FREE, GUI, ROOT, WIN, expected_pixels, stock, v
from test_v13 import RECV
from test_v14 import CLOCK, TIMERS
from test_v15 import base


class Held(MediaReplies):
    case = None
    forward_without_timer = True

    def create(self, seq):
        calls = super().create(seq)
        if self.abort:
            # Keep the full synthetic task pool inside mapped RAM.
            calls[3] = (*calls[3][:2], 0x20012)
        return calls

    def begin(self):
        super().begin()
        if not self.abort:
            return
        # One waiting receiver. Link it to the synthetic queue and task
        # pools with the same ID that the create service returned.
        self.code.append((0x80001632, 0x80001670))
        k = self.load(self.seq+8) >> 1
        slot = k & 0xffff
        for addr, value in [(0x467c, WAITER-84*(slot-1)), (0x46b0, slot),
                            (WAITER+12, 0xfe0fce89), (WAITER+16, self.seq),
                            (WAITER+20, self.stage_object), (WAITER+0x40, k),
                            (WAITER+0x4c, 4 << 8)]:
            self.store(addr, value)
        self.poll_expected = False
        self.param = 0  # No window release inside the original key dispatch.
        if not self.use_timer:
            self.arm_timer()  # Empty list only. No timer registration.

    def stall(self, pixels, mode, case="normal"):
        if not self.abort:
            return super().stall(pixels, mode, case)
        self.case = case
        self.at = 9 if case == "timer" else 24
        if case in ("timer", "delayed"):
            self.tick()
            self.race = (0x1ba8, self.at-1, *self.race[2:])
        self.scenario = mode
        try:
            self.stock_refresh(pixels, drop=True)
            v.require(mode == "timeout", "unexpected sync completion")
        except base.SyncStalled:
            v.require(mode == "sync" and 0xfe268b14 not in self.trace, "XIMR after sync")
        self.scenario = False
        self.stop_at = None
        self.protect_ring(UC_PROT_READ)
        due = case in ("timer", "delayed")
        v.require(self.observed == self.at+1 and not self.race and self.nested is None and
                  self.load(GUI+12) == 1 and not self.load(self.s["stop_pending"]) and
                  not self.load(self.s["used"]) and self.load(DIRTY) and self.load(ROOT+40) == WIN and
                  self.ring() == self.frozen and self.delivered is None and not self.writes and
                  list(self.fifo) == ([1] if due else []) and
                  self.load(self.seq+32) == (0 if due else 0x8000), "unexpected abort progress")
        if due:
            v.require(self.load(TIMERS+4) == TIMERS, "timer still linked")
        print("PASS:", case, mode, self.at, "completed waits, queued abort, no CtrlSrv handoff")

    def change(self):
        super().change()
        if self.case == "different-poll":
            if self.observed == 1:
                # The abort pointer is not visible at hint time. Publish
                # it at the actual dequeue instead.
                self.store(0x4910, 0)
            else:
                v.require(self.load(self.s["used"]) == 1 and not self.load(GUI+12),
                          "unexpected poll was lost or processed before recovery")

    def add_wait(self, steps, original):
        start = len(steps)
        super().add_wait(steps, original)
        if self.case == "different-poll" and self.planned == 1:
            def poll(q, dst, flags, timeout):
                v.require(self.observed == 1, "wrong poll")
                self.store(0x4910, self.seq)
                self.store(dst, self.event_ptr)
                return 0

            steps.insert(start+1, (0x1b68, (QUEUE >> 1, None, 0, 0x8000cb1c), poll))

    def recovery(self, pixels, case):
        # Let the real display sender observe consumer progress, restore
        # its original wait callback and then resume the actual GUI loop.
        self.case = case
        self.at = 20
        if case == "coincident":
            self.tick()
            self.race = (0x1ba8, self.at-1, *self.race[2:])
        if case == "freed":
            self.store(WAITER+72, 0xff00)
            self.cpu.mem_protect(self.seq, 4096, UC_PROT_NONE)
        self.scenario = "timeout"
        self.stock_refresh(pixels)
        self.scenario = False
        queued = case != "different-poll"
        v.require(self.observed == self.at and self.load(GUI+12) == int(queued) and self.load(WIN)
                  and not self.delivered and not self.writes and not self.load(self.s["used"])
                  and self.load(DISPLAY+36) == base.ORIGINAL,
                  "lost abort or early dispatch")
        if not queued:
            v.require(not self.fifo and self.load(self.seq+32) == 0x8000, "unexpected completion")
            print("PASS: late publication at dequeue, copy held until recovery, linked timer veto")
            return
        if case == "coincident":
            # The timer posted in the final display wait. Let the actual
            # sequencer exit before the GUI sees its next queued record.
            v.require(not self.race and list(self.fifo) == [1], "missing expiry")
            self.frozen = self.ring()
            self.finish()
            self.store(WAITER+72, 0xff00)
            self.cpu.mem_protect(self.seq, 4096, UC_PROT_NONE)
        if case == "returned":
            media_return(self)
        if case == "replaced":
            self.store(self.stage_object+36, 0x20000)
        if case == "duplicate":
            self.cpu.mem_write(WAITER-84, bytes(self.cpu.mem_read(WAITER, 84)))
        if case == "broken-list":
            self.store(TIMERS+4, 3)

        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0

        steps = [(RECV, (QUEUE, None, 0), receive)]
        live = case == "returned" or (case == "no-timer" and self.forward_without_timer)
        if live:
            steps = self.allocator([*steps, (FREE, (WIN,), 0), *self.ctrl_service()])
        writes = list(self.writes)
        self.drive(None, RECV, steps)
        v.require(not self.load(GUI+12) and bool(self.delivered) == live and
                  bool(self.load(WIN)) != live and self.writes == writes and not self.fifo,
                  "wrong controller disposition")
        if live:
            self.frozen = self.ring()
            self.controller()
            v.require(list(self.fifo) == [1] and not self.load(self.seq+32), "controller reply")
            self.finish(window_open=False)
        if case == "pending":
            media_return(self)
        print("PASS: display recovery", case, "one transfer and exit" if live else "no forwarding")


def main(out, rom_path, dest=None, *, profile=profile, replay=Held, recovery_pending=True):
    test_v15.main(out, rom_path, dest, profile=profile, replay=replay, abort_cases=())
    if dest:
        return
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    packets = stock(rom)
    pixels = expected_pixels(core, symbols)

    def new(case):
        r = replay(rom, core, symbols, packets)
        r.start(pixels)
        r.prepare(rom, True)
        r.use_timer = case not in ("no-timer", "freed", "replaced", "duplicate", "broken-list")
        r.overdue_media = case in ("media", "pending", "returned")
        if case == "wrap":
            r.store(CLOCK, 0xffffff00)
        r.begin()
        return r

    for case in ("delayed", "media", "no-timer", "wrap"):
        r = new(case)
        r.stall(pixels, "sync" if case == "wrap" else "timeout", case)
        if case == "delayed":
            r.finish()
            print("PASS: delayed GUI timer completed one transfer and task exit")
        else:
            if case == "media":
                media_return(r)
            if case == "wrap":
                v.require(r.load(CLOCK) < 2000, "clock did not wrap")
            print("LIMIT:", case, "GUI stage remains pending without display or GUI timer")
    for case in ("different-poll", "coincident", "freed", "replaced", "duplicate",
                 "broken-list", "armed", "returned", "no-timer"):
        new(case).recovery(pixels, case)
    if recovery_pending:
        new("pending").recovery(pixels, "pending")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
