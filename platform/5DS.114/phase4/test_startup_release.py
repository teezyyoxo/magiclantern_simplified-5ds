# SPDX-License-Identifier: GPL-2.0-or-later
"""V59. Place a repeat callback on either side of the event clear and release."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR

from test_services import STOP
from test_startup_resample import (AFTER, ARM_TIMER, CANCEL, COUNT, CURRENT, DMA, END, EVENT,
                                   OWNER, PATTERNS, PORT, REFERENCE, SAMPLE, SLOT, SWITCH,
                                   TIMER, TRIGGER, Measured, Pipeline, Repeat, bundle, stock,
                                   v, verify_v33)

# Pause before the clear call, after its return or after the decrement.
CASES = {"pending": 0xfe3df8ba, "cleared": 0xfe3df8be, "released": AFTER}


class Release(Repeat):
    restarting = False
    halt = None

    def blocked(self):
        self.profile_name = "after"
        self.moves = []
        super().blocked()

    def step(self, cpu, pc, size, data):
        if pc == self.halt:
            cpu.emu_stop()
            return
        if self.restarting and pc == END:
            self.restarting = False
            return
        if self.running_dma and self.now >= 1581 and pc in (0xfe3ddc46, 0xfe3ddc0e):
            self.moves.append((pc, self.load(COUNT)))
        super().step(cpu, pc, size, data)

    def verify_stop(self):
        Pipeline.verify_stop(self)
        rows, _, _, checks, _ = PATTERNS["center"]
        self.results = b"".join(rows)+bytes(int(s != "equal") for s in checks)
        for i, result in enumerate(self.results):
            v.require(self.sample_index == i and self.load(SLOT+24) == DMA, "first sample")
            self.copy(SAMPLE, REFERENCE, 292)
            if result:
                self.store(SAMPLE, self.load(SAMPLE) ^ 1)
            self.store(PORT+52, 0)
            self.deliver(False)
            v.require(self.resume_dma() == SWITCH and self.load(SLOT+48) == DMA, "sample block")
            self.deliver(True)
            if i+1 < len(self.results):
                v.require(self.resume_dma() == SWITCH, "next sample")
        self.halt = boundary = CASES[self.point]
        v.require(self.execute_slice(self.start_task(DMA), boundary) == boundary
                  and self.load(CURRENT) == DMA and self.now == 1581, "release boundary")
        self.halt = None
        self.prior = self.load(EVENT+8), self.load(COUNT)
        # Use the real callback on an isolated stack. Arrival while the
        # worker is executing is a controlled input, not a timing claim.
        saved = self.cpu.context_save()
        v.require(self.inject(TRIGGER) == STOP, "callback return")
        self.cpu.context_restore(saved)
        self.post = self.load(EVENT+8), self.load(COUNT)
        v.require(self.execute_slice(boundary | 1, END) == END, "end of first sweep")
        self.live = False
        if self.point == "pending":
            self.sleep()
        else:
            # Resume the event loop without inserting a sleep.
            self.restarting = self.live = True
            v.require(self.execute_slice(END | 1) == SWITCH and self.load(CURRENT) == OWNER,
                      "second controller wait")
            self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
            self.sweep("uniform")
        self.verify_release()

    def sleep(self):
        v.require(self.execute_slice(END | 1) == SWITCH and self.load(CURRENT) == OWNER,
                  "pending event cleared")

    def verify_release(self):
        pending = self.point == "pending"
        released = self.point == "released"
        inc, dec = 0xfe3ddc46, 0xfe3ddc0e
        before = (32 if pending else 0, int(not released))
        after = (32, before[1]+1)
        ends = [(1581, 0 if pending else 32, 1, 1)]
        timers = [(ARM_TIMER, 1581), (CANCEL, 1581)] if released else []
        moves = [(dec, 1), (inc, 0)] if released else [(inc, 1), (dec, 2)]
        if not pending:
            ends.append((3117, 0, 0, 1))
            moves.append((dec, 1))
            timers.append((ARM_TIMER, 3117))
        v.require(self.prior == before and self.post == after
                  and self.signals == [(42, 32, 2), (1581, 32, after[1])], "post placement")
        v.require(self.moves == moves and self.ends == ends and self.timers == timers,
                  "release order")
        v.require(self.load(COUNT) == int(pending) and self.load(TIMER) == (0xffffffff if pending else 49)
                  and not self.load(EVENT+8) and self.load(CURRENT) == OWNER, "release result")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name in CASES:
        class Probe(Release):
            point = name

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
            else:
                raise AssertionError("missing consumer")
        print("PASS:", name, "2 starts, before", r.prior, "after", r.post,
              "sweep ends", r.ends, "timer operations", len(r.timers))
    v.require(runs == 6, "release coverage")
    print("PASS: 6 release starts, 12 sampling posts and 10 sweeps")
    print("LIMIT: controlled callback placement, clock, service replies and interrupts.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
