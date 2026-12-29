# SPDX-License-Identifier: GPL-2.0-or-later
"""V57. Follow activity across later work, DMA task sleep and idle timer service."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import STACK, STOP
from test_startup_drain import COMMAND, FREE, POOL, REQUESTS
from test_startup_marker_reset import FIRST, LAST, SOURCE, startup_copy
from test_startup_resample import (ARM_TIMER, CANCEL, COUNT, CURRENT, DMA, END, EVENT, MARK,
                                   OWNER, PORT, SLOT, SWITCH, TIMER, Measured, Repeat, bundle,
                                   stock, v, verify_v33)

IDLE = [(0xfe3df8d8, 0xfe3df90c), (0xfe3dde32, 0xfe3dde5e),
        (0xfe3e07a8, 0xfe3e086e), (0xfe4c3f5c, 0xfe4c3f60)]


class Activity(Repeat):
    watching = False

    def step(self, cpu, pc, size, data):
        if self.watching:
            if pc in (0xfe3ddc46, 0xfe3ddc0e):
                self.pairs.append((pc, self.load(COUNT)))
            if pc == 0xfe3de23c:
                v.require(self.load(FREE+16) >> 16 == 31, "later pool")
                return
            if pc == 0xfe3df90c:
                ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
                pair = self.load(ptr+4)
                v.require(self.load(EVENT+8) == 4 and ptr == POOL+16*19
                          and (self.load(ptr), pair & 65535, pair >> 16) == REQUESTS[0]
                          and self.load(ptr+8) == 0xfe3dd5dd, "later dequeue")
                self.served_at.append(self.now)
                return
            if pc == 0xfe3dd5dc:
                self.callback_at.append(self.now)
            if pc in (0xfe3df8d8, 0xfe3dde32, 0xfe3e07a8, 0xfe3df902):
                self.idle_path.append((pc, self.now, self.load(EVENT+8), self.load(COUNT)))
        super().step(cpu, pc, size, data)

    def wake(self, event, entry, *args):
        pc = self.inject(entry, *args)
        v.require(pc == SWITCH and self.load(CURRENT) == DMA
                  and self.load(EVENT+8) == event, "later wake")
        self.task_contexts[OWNER] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))

    def sleep_again(self):
        self.live = False
        v.require(self.execute_slice(END | 1) == SWITCH and self.load(CURRENT) == OWNER, "later sleep")
        self.task_contexts[DMA] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))
        self.live = True

    def verify_stop(self):
        super().verify_stop()
        self.live = self.watching = True
        self.sample_index = 0
        self.pairs = []
        retained = int(self.index is not None)
        timer_index = len(self.timers)
        self.served_at, self.callback_at, self.idle_path = [], [], []
        self.code = [*self.code, *IDLE]
        self.store(STACK-16384, 0)
        self.wake(4, 0xfe3de1d9, *REQUESTS[0], 0)
        self.during = self.load(COUNT), self.load(TIMER)
        v.require(self.resume_dma() == SWITCH and self.load(CURRENT) == OWNER
                  and self.load(SLOT+24) == DMA, "later transfer")
        v.require(self.execute_slice(self.start_task(OWNER)) == STOP, "submit return")
        self.store(PORT+52, 0)
        self.deliver(False)
        v.require(self.resume_dma() == END, "later completion")
        self.sleep_again()
        self.end_pair = self.load(COUNT), self.load(TIMER)
        v.require(self.served_at == [3117] and self.callback_at == [3119]
                  and self.load(COMMAND+16) == 32 and self.load(FREE+16) == 32+(32 << 16)
                  and not self.load(EVENT+8), "short drain")
        v.require(self.pairs == [(0xfe3ddc46, retained), (0xfe3ddc0e, retained+1)]
                  and self.during == (retained+1, 0xffffffff)
                  and self.end_pair == (retained, 0xffffffff if retained else 49),
                  "later balance")
        expected = [] if retained else [(CANCEL, 3117), (ARM_TIMER, 3119)]
        v.require(self.timers[timer_index:] == expected, "later timers")
        if not retained:
            self.idle_timer()
        self.last_pair = self.load(COUNT), self.load(TIMER)
        v.require(self.last_pair == (retained, 0xffffffff) and self.load(MARK) == 1
                  and not self.load(EVENT+8) and self.load(CURRENT) == OWNER
                  and self.timers[timer_index:] == expected, "idle result")

    def idle_timer(self):
        # The host delivers only the callback actually requested by the
        # preceding release. Execute its event, command, interrupt and return.
        self.now += 4000
        self.wake(8, 0xfe3ddbe3)
        v.require(self.resume_dma() == SWITCH and self.load(CURRENT) == OWNER
                  and self.load(SLOT+24) == DMA and self.load(TIMER) == 49, "idle wait")
        v.require(self.execute_slice(self.start_task(OWNER)) == STOP
                  and self.load(TIMER) == 0xffffffff, "timer return")
        self.store(PORT+52, 0)
        self.deliver(False)
        v.require(self.resume_dma() == END and not self.load(EVENT+8), "idle completion")
        self.sleep_again()
        v.require(self.idle_path == [(0xfe3df8d8, 7119, 8, 0), (0xfe3dde32, 7121, 8, 0),
                                    (0xfe3e07a8, 7121, 8, 0), (0xfe3df902, 7121, 8, 0)],
                  "idle dispatch")
        v.require(all(self.load(PORT+n) == 0 for n in (4, 16, 20, 124))
                  and self.load(0xd209066c) == 0 and self.load(0xd2090668) == 0x80000000
                  and all(self.load(0xd20b0a14+n) == 0x4c0003 for n in range(4, 80, 4)),
                  "idle register state")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    # The V56 test compares every byte of the entire initialized-data
    # destination. Check the timer and count in its source range as well.
    image = rom.read_bytes()
    offset = SOURCE-0xfe000000+TIMER-FIRST
    v.require(FIRST <= TIMER == COUNT-4 < LAST-7
              and image[offset:offset+8] == b"\xff"*4+bytes(4), "startup activity data")
    startup_copy(image)
    runs = idle = 0
    for label in ("after", "both"):
        class Probe(Activity):
            profile_name = label

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "startup advanced")
                runs += 1
                idle += int(bool(r.idle_path))
            else:
                raise AssertionError("missing activity observation")
        print("PASS:", label, "2 starts, count during and after short request", r.during[0],
              r.end_pair[0], "idle serviced", bool(r.idle_path))
    v.require((runs, idle) == (4, 2), "activity coverage")
    print("PASS: 4 scheduler starts, 8 sweeps, 4 later requests and 2 idle callbacks")
    print("LIMIT: callbacks, clock, interrupts and data supplied. Startup copy in separate memory.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
