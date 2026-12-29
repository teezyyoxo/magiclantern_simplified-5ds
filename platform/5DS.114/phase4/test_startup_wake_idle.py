# SPDX-License-Identifier: GPL-2.0-or-later
"""V58. Submit new work after the idle event and run the wake-up sequence."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_activity import (ARM_TIMER, COMMAND, COUNT, CURRENT, DMA, END, EVENT, FREE,
                                   MARK, OWNER, POOL, PORT, REQUESTS, SLOT, SWITCH, TIMER,
                                   Activity, Measured, bundle, stock, v, verify_v33)

PINS, ENGINE = 0xfe3ddcc2, 0xfe3ddd88
ENABLE = 0xd209066c


class Wake(Activity):
    following = False
    profile_name = "after"

    def step(self, cpu, pc, size, data):
        if self.following:
            if pc == 0xfe3de23c:
                v.require(self.load(FREE+16) >> 16 == 31, "wake pool")
                return
            if pc == 0xfe3df90c:
                ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
                self.dequeues.append((self.now, ptr-POOL, self.load(EVENT+8), self.load(COUNT)))
                return
            if pc in (PINS, ENGINE, 0xfe3dde5e, 0xfe3dd5dc):
                self.sequence_seen.append((pc, self.now))
            if pc == 0xfe3dde78:
                self.polls += 1
                self.in_poll = True
            if pc == 0xfe3dde7c:
                self.in_poll = False
            if pc == 0xfe3df8a6:
                self.resumed.append((self.now, cpu.reg_read(REGS[0])))
            if pc == 0xfe3dde86:
                self.sleeps.append(self.now)
        super().step(cpu, pc, size, data)

    def verify_stop(self):
        super().verify_stop()
        v.require(self.now == 7121 and not self.load(ENABLE) and self.load(COUNT) == 0,
                  "idle starting state")
        initial = len(self.timers)
        self.watching = False
        self.following = True
        self.code = [*self.code, (PINS, 0xfe3dde32)]
        del self.supplied[PINS], self.supplied[ENGINE]
        self.dequeues, self.sequence_seen, self.resumed, self.sleeps = [], [], [], []
        self.in_poll = False
        self.polls = 0
        self.store(STACK-16384, 0)
        self.wake(4, 0xfe3de1d9, *REQUESTS[0], 0)
        v.require(self.resume_dma() == SWITCH and self.load(CURRENT) == OWNER
                  and self.load(SLOT+24) == DMA, "wake controller")
        v.require(self.execute_slice(self.start_task(OWNER)) == STOP, "post return")
        for _ in range(16):
            if self.next_irq is None:
                self.advance_clock()
            else:
                ready = self.in_poll and self.polls == self.ready_on
                self.store(PORT+52, int(ready)*17 << 8)
                self.deliver(False)
            pc = self.resume_dma()
            if pc == END:
                break
            v.require(pc == SWITCH and self.load(CURRENT) == OWNER, "wake state")
        v.require(pc == END, "post-idle service")
        self.sleep_again()
        self.summary2 = (self.load(ENABLE), self.load(COUNT), self.load(TIMER), self.load(MARK))
        self.pin_state = [self.load(0xd20b0a14+n) for n in range(4, 80, 4)]
        count = self.ready_on or 5
        waits = count-1 if self.ready_on else count
        done = {1: 7127, 3: 7151, None: 7185}[self.ready_on]
        v.require(self.sequence_seen == [(PINS, 7121), (ENGINE, 7121), (0xfe3dde5e, 7121),
                                         (0xfe3dd5dc, done)]
                  and self.pin_state == [0xa0005c]*17 + [0x2000dc]*2, "wake sequence")
        v.require(self.polls == count and self.sleeps == [7125+12*i for i in range(waits)]
                  and self.resumed == [(done-2, int(self.ready_on is None))], "wake polling")
        v.require(self.dequeues == [(done-2, 320, 4, 1)] and self.now == done
                  and self.summary2 == (1, 0, 49, 1) and not self.load(EVENT+8)
                  and self.timers[initial:] == [(ARM_TIMER, done)]
                  and self.load(FREE+16) == 32+(32 << 16) and self.load(COMMAND+16) == 32,
                  "post-idle drain")



def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = polls = waits = 0
    for label in (1, 3, None):
        class Probe(Wake):
            ready_on = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                polls += r.polls
                waits += len(r.sleeps)
            else:
                raise AssertionError("missing wake observation")
        print("PASS:", label, "2 starts,", "polls", r.polls, "readiness", r.resumed,
              "short callback and timer request at", r.now)
    v.require((runs, polls, waits) == (6, 18, 14), "wake coverage")
    print("PASS: 6 post-idle starts, 18 polls, 14 delays, 6 callbacks and 6 new timer requests")
    print("LIMIT: supplied work, interrupt timing, status and register values. No physical clocks.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
