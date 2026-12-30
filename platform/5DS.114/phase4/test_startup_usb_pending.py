# SPDX-License-Identifier: GPL-2.0-or-later
"""V65. Put a sender to sleep on the USB completion before running the worker."""
from gc import collect
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_signal_callers import CLEAR, INC, DEC, WAIT, WAKE
from test_startup_usb_exchange import (CASES, COUNT, CURRENT, DONE, DRIVER, FLAG, HEAD, IDLE,
                                        LOCK, MODE, MSG, NEXT, QUEUE, REGS, RING, STOP, SWITCH,
                                        TIMER, TWO, WORK_SP, Joined, bundle, run_pair, services,
                                        stock, v, verify_v33)

CALLER, TOP = MSG+2048, MSG+4096


class Pending(Joined):
    def tick(self):
        self.store(CURRENT+4, 1)
        self.inject(0x80001bbf, self.now//1000, self.now%1000*1000000)
        self.store(CURRENT+4, 0)

    def pair(self, mode):
        if mode != 1:
            return
        self.actions, self.other, self.posts16, self.worker = [], [], [], []
        self.logs, self.steps, self.frees, self.callbacks, self.results = [], [], [], [], []
        self.inputs = iter(services((2,)))
        self.linking = True
        self.setup_driver()
        # The kernel timer may find a task that was already unblocked.
        self.code.append((0x80001976, 0x8000197a))
        cpu = self.cpu
        # Supply a ready priority-24 sender with the V53 task timer layout.
        # The sender and USB worker use separate stacks and real wait objects.
        self.store(CURRENT, CALLER)
        row = self.set_ready(CALLER, 24)
        cpu.mem_write(CALLER+60, bytes((128, 1)))
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, TOP)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.store(MODE, 0)
        count, before = self.load(COUNT), len(self.counts)
        self.slice(0xfe2db0a7, SWITCH)
        due = self.load(CALLER+52)*1000 + self.load(CALLER+56)//1000000
        v.require(self.load(CURRENT) == IDLE and self.load(HEAD) == CALLER+40
                  and due == self.now+15000 and not self.load(row)
                  and self.load(DONE) == self.load(DONE+4) == CALLER and self.load(DONE+8) == 0xffffffff
                  and self.load(RING) == MSG and self.load(MSG) == 24
                  and self.load(QUEUE+16) == 0x1000a, "sender blocked")
        saved = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        # Choose ordering at exactly the same timestamp. No time advances
        # inside the worker or during dispatch of the two ready tasks.
        self.now = due
        if self.expire_first:
            self.tick()
            v.require(not self.load(HEAD) and not self.load(DONE) and self.load(row) == CALLER,
                      "timer removes waiter")
        cpu.reg_write(UC_ARM_REG_SP, WORK_SP)
        self.slice(0xfe49d34b, NEXT)
        if not self.expire_first:
            self.tick()
        v.require(self.load(row) == CALLER and self.load(DONE+8) == int(self.expire_first)
                  and self.load(QUEUE+16) == 10 and not self.load(DONE), "completion handoff")
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "DMA scheduled first")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        v.require(self.load(CURRENT) == CALLER, "sender scheduled second")
        cpu.context_restore(saved[0])
        self.slice(saved[1], 0xfe54d084 if self.expire_first else STOP)
        self.linking = False
        self.check_deadline(count, before)

    def check_deadline(self, count, before):
        late = self.expire_first
        v.require(self.results == [(0xfe49d91e, 9 if late else 0, int(late))]
                  and self.load(DONE+8) == int(late) and self.load(LOCK+8) == 1
                  and self.load(DRIVER+28) == 2 and self.load(MODE) == (0 if late else 2),
                  "completion result")
        v.require(self.callbacks == ([] if late else [(0xfe46d90c, 2)])
                  and (not late or self.cpu.reg_read(REGS[2]) == 0x20c)
                  and self.frees == [24] and not self.load(HEAD), "sender continuation")
        v.require(self.worker == [WAKE, CLEAR, WAIT] and self.posts16 == [(self.live, 16, count+1, 0)]
                  and self.counts[before:] == [(self.now, INC, count), (self.now, DEC, count+1)]
                  and self.load(COUNT) == count and self.load(TIMER) == 0xffffffff
                  and self.load(FLAG) == 1, "worker and timer")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for first in (False, True):
        class Probe(Pending):
            expire_first = first

        for name, times in CASES.items():
            for r in run_pair(Probe, data, packets, name, times):
                runs += 1
            print("PASS:", name, "deadline first", first, "take and count", r.results[0][1:])
            del r
            collect()
    v.require(runs == 8, "deadline coverage")
    print("PASS: 8 starts, 4 timed handoffs and 4 timeout diagnostics")
    print("LIMIT: explicit timing and sender task. Stops at the diagnostic before any recovery.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
