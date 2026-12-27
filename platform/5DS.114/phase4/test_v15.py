# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V15. Run the actual GUI post through DryOS task selection."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_NONE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_R0
import test_post as post
import test_v12 as base
import verify_v15 as profile
from test_gui_start import RING
from test_v10 import NEXT, LOG, GUI, expected_pixels, stock, v
from test_v13 import MUTEX, LOCK, REQUEST
from test_v14 import Guard, CLOCK, TIMERS, snapshot

LOCK_OBJ = 0x103800


class Scheduled(Guard):
    overdue_media = False
    inside = False
    switched = False

    def create(self, seq):
        calls = super().create(seq)
        # Keep the DryOS slot small and the generation nonzero.
        self.q = 0x20004 if seq == REQUEST else 0x20006
        calls[2] = (*calls[2][:2], self.q)
        return calls

    def begin(self):
        super().begin()
        self.code += post.KERNEL[1:] + [
            (0x268, 0x284), (0x330, 0x33a), (0x80002450, 0x80002486),
            (0x8000570c, 0x80005742), (0x800057e4, 0x800058ac),
            (0x186e, 0x1876), (0x1ada, 0x1aee), (0xfe333994, 0xfe3339b8)]
        self.stage_object = post.fixture(self, NEXT, self.q, 0x11 if self.abort else 0x15)

    def change(self):
        if self.case == "oldest" and self.observed == 1:
            # The actual lifecycle event is first, followed by 64 keys.
            # A scan of the newest 64 misses the only shutdown record.
            self.store(GUI+12, 65)
            self.store(GUI+0x28, self.after_keys)
        if self.case == "replacement" and self.observed == 3 and self.deleted:
            # Delete the queue and withdraw the state page between
            # observations. A stale pointer remains published at 4908.
            self.store(self.stage_object+36, 0x20000)
            self.cpu.mem_protect(self.seq, 4096, UC_PROT_NONE)
            return
        super().change()

    def measure(self, cpu, pc, size, data):
        if self.protected and cpu.reg_read(UC_ARM_REG_CPSR) & post.IRQ:
            self.masked += 1

    def media_done(self):
        if not self.overdue_media:
            return super().media_done()
        # Leave the actual file manager callback pending. Deliver the last
        # timer tick on the media mask, before the GUI record exists.
        v.require(self.media and self.load(0x492c) == 0x80, "expected pending media")
        self.store(CLOCK, self.load(CLOCK)+400)
        self.call(0xfe46d9cb, (10000000,), None, *LOCK, *self.notify(0),
                  (0xfe3f3e0c, (0x8c, 22), 0), LOCK[0], (0xfe3f3daa, (0x99,), 0))
        v.require(self.load(TIMERS+4) == TIMERS and not self.load(self.seq+32),
                  "media timer did not advance")

    def ctrl_service(self):
        if not self.abort:
            return super().ctrl_service()
        return [(LOG, (0x84, 1), 0), (0xfe513238, (0x1000014f, 0, 0x20800, 3), 0)]

    def direct_route(self, unlock):
        # Execute the two logger fast returns, nested IRQ mask, post,
        # mutex release and scheduler. Only the stack swap is simulated.
        return [] if self.case == "buffered" else [
            (post.SWITCH, (post.WAITER+80, 0, NEXT+80), self.switch_back)]

    def switch_back(self, *_):
        v.require(self.inside and self.load(post.CURRENT) == post.WAITER and
                  not post.depth(self, NEXT) and not self.load(LOCK_OBJ+16) and
                  not self.switched, "early or duplicate task switch")
        self.switched = True
        self.store(post.CURRENT, NEXT)
        return 0

    def step(self, cpu, pc, size, data):
        # Run V15's extra critical sections. The original producer,
        # timer and display fixture still supply their own lock calls.
        if pc in (0xfe3f4440, 0xfe3f4448) and (not self.pending or self.pending[0][0] != pc):
            return
        if self.protected and pc == post.HOLD:
            v.require(not self.inside and cpu.reg_read(UC_ARM_REG_CPSR) & post.IRQ,
                      "unprotected scheduler hold")
            self.inside = True
        if self.inside:
            if pc in (post.POST, LOG, 0x1b40):
                masked = bool(cpu.reg_read(UC_ARM_REG_CPSR) & post.IRQ)
                v.require(post.depth(self, NEXT) == 1 and masked == (pc != 0x1b40),
                          "wrong mask or nesting at post/release")
                if pc == post.POST:
                    v.require(cpu.reg_read(UC_ARM_REG_R0) == self.q, "wrong destination")
                if pc == 0x1b40:
                    self.protected = False
                return
            if pc == post.RESUME:
                v.require(not self.protected and not self.load(LOCK_OBJ+16) and
                          not cpu.reg_read(UC_ARM_REG_CPSR) & post.IRQ and
                          post.depth(self, NEXT) == 1 and not self.fifo and
                          not self.load(self.seq+32) and self.load(post.DEST) == int(self.abort),
                          "resume before release or failed notification")
                # Bridge the actual delivered word to the task replay.
                self.fifo.append(self.load(post.DEST))
            if pc == 0x1ba8:
                v.require(not post.depth(self, NEXT) and self.load(post.CURRENT) == NEXT and
                          not cpu.reg_read(UC_ARM_REG_CPSR) & post.IRQ and
                          self.switched == (self.case != "buffered"), "dispatch did not resume")
                self.inside = False
        super().step(cpu, pc, size, data)

    def stall(self, pixels, mode, case="normal"):
        self.deleted = case == "generation"
        q = self.stage_object
        if case in ("busy", "buffered"):
            self.masked = 0
            self.cpu.hook_add(UC_HOOK_CODE, self.measure)
        if case == "oldest":
            self.store(GUI+0x28, self.producer_slot)
            for _ in range(64):
                self.store(GUI+12, 0)
                self.event(0, 3)
            self.after_keys = self.load(GUI+0x28)
            self.store(GUI+0x28, self.slot)
            self.store(GUI+12, 1)
        if case == "buffered":
            post.fixture(self, NEXT, self.q, None)
        self.store(0x46c0, MUTEX >> 1)
        self.store(0x5d5c, LOCK_OBJ-28*((MUTEX >> 1)-1))
        self.store(LOCK_OBJ+16, NEXT)
        faults = {"queued": (q+16, 0x1000a), "full": (q+16, 0xa000a),
                  "senders": (q+12, 0x10000), "nested": (NEXT+72, 1 << 24)}
        if case in faults:
            self.store(*faults[case])
        reject = case in faults or case in ("media", "no-timer", "delayed", "wrap")
        super().stall(pixels, mode, "replacement" if self.deleted else case,
                      reject=reject, remaining=64 if case == "oldest" else 0)
        v.require(not self.inside and post.depth(self, NEXT) == int(case == "nested"),
                  "unbalanced scheduler hold")
        if reject:
            v.require(not self.switched and not self.fifo and not self.writes and
                      self.load(self.seq+32) == 0x8000 and self.load(post.DEST) == 0xdeadbeef,
                      "unsafe shortcut")
        elif self.fifo and case != "timer":
            v.require(self.switched == (case != "buffered") and not self.load(q+12) and
                      self.load(q+16) == (0x1000a if case == "buffered" else 10), "wrong kernel delivery")
        if self.deleted:
            print("PASS: changed queue generation, no access to retired state")
        if case == "oldest":
            v.require(self.load(GUI+12) == 64 and not self.load(self.s["used"]) and
                      self.load(RING+16*self.producer_slot+4) == 3, "unexpected key consumption")
            print("PASS: oldest of 65 records, 64 keys still queued")
        if case in ("busy", "buffered"):
            v.require(0 < self.masked < 1000, "unexpected masked path")
            print("OBSERVED: masked instruction callbacks during final check and post", case, self.masked)

    def late_tick(self):
        # Same relative order as the V14 control, except that in V15
        # the abort task must still be alive when its late timer fires.
        v.require(self.media is None and self.load(TIMERS+4) != TIMERS and
                  self.load(self.seq+32) == 0x8000 and not self.writes, "premature exit")
        self.call(0xfe46d9cb, (10000000,), None, *LOCK, *self.notify(1),
                  (0xfe3f3e0c, (0x8c, 22), 0), LOCK[0], (0xfe3f3daa, (0x99,), 0))
        v.require(self.load(TIMERS+4) == TIMERS, "expiry still linked")
        self.finish()
        print("PASS: late timer unlinked before abort exit, CtrlSrv callback withheld")


def main(out, rom_path, dest=None, *, profile=profile, replay=Scheduled,
         abort_cases=("media", "no-timer", "delayed", "wrap")):
    if dest:
        import test_static
        import test_v10
        import test_v11
        bg = bytes.fromhex("121212ff") * (test_static.W*test_static.H)
        test_static.BACKGROUND = test_v10.BACKGROUND = test_v11.BACKGROUND = bg
        base.Passive.background = bg
    else:
        post.run(rom_path)
        base.main(out, rom_path, profile)
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    packets = stock(rom)
    pixels = expected_pixels(core, symbols)

    def new(case):
        r = replay(rom, core, symbols, packets)
        r.start(pixels)
        abort = case in ("delayed", "wrap", "timer", "media", "no-timer")
        r.prepare(rom, abort)
        r.use_timer = abort and case != "no-timer"
        r.overdue_media = case == "media"
        if case == "wrap":
            r.store(CLOCK, 0xffffff00)
        r.begin()
        return r

    for case, mode in [("busy", "timeout"), ("timer", "sync")]:
        r = new(case)
        r.stall(pixels, mode, case)
        if dest and case == "busy":
            snapshot(r, pixels, dest, "shoot", profile.TAG)
        r.finish()
        if dest and case == "timer":
            snapshot(r, pixels, dest, "abort", profile.TAG)
        print("PASS: one transfer and sequencer exit", case)
    if dest:
        return
    for case in ("normal", "early", "owned", "buffered", "oldest", "timer", "lost"):
        r = new(case)
        r.stall(pixels, "sync" if case == "normal" else "timeout", case)
        r.finish(lost=case == "lost")
        print("LIMIT: sender termination requested" if case == "lost" else "PASS: sequencer exit", case)
    for case in (*abort_cases, "nested", "generation",
                 "queued", "full", "senders", "cancel", "replacement", "mutex", "dialog",
                 "logging", "late-busy", "lost-ready", "foreign-irq", "invalid", "waiter", "stale"):
        r = new(case)
        r.stall(pixels, "timeout", case)
        v.require(not r.handoffs and not r.fifo, "unexpected shortcut")
        if case == "media":
            v.require(r.media is not None, "expected pending media callback")
            print("LIMIT: timer advanced media, normal controller received abort, no GUI shortcut")
        if case == "delayed":
            r.late_tick()
    new("late").late_cancel(pixels)
    r = new("recover")
    r.stock_waits()
    r.recover(pixels)
    print("OFFLINE: synthetic queues, stack swap, media, peripherals and IRQ delivery.")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:]))
