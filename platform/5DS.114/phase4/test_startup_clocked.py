# SPDX-License-Identifier: GPL-2.0-or-later
"""V51. Put the device delay and the startup wait on the same DryOS timer list."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

from test_services import STACK, STOP
from test_startup_queue import RUN
from test_startup_registration import (CURRENT, FLAGS, LOG, OWNER, POSTER, PRIORITY, SLOT, SWITCH,
                                       Registration, bundle, expected_pixels, stock, v, verify_v33)

IDLE = POSTER+0x100
TIMER = [(0xfe3f4500, 0xfe3f4504), (0x1f98, 0x1fc4), (0x1cb0, 0x1cb4),
         (0x80000da6, 0x80000dce), (0x8000186c, 0x800018c6), (0x80001936, 0x80001950)]
HEAD = 0x468c
SECOND = 1000000000
DELAY = 100000000


class Clocked(Registration):
    scenario = "wake"
    service_at = DELAY
    expire_during_work = False

    @property
    def count_at_delete(self):
        return int(self.service_at >= SECOND or self.expire_during_work)

    def clock(self, seconds, ns):
        self.store(seconds, 0)
        self.store(ns, 0)
        return 0

    def blocked(self):
        with self.allow(*TIMER):
            self.timed_wait()

    def activate_worker(self, worker):
        cpu = self.cpu
        # A supplied task record starts suspended. Run the native activation
        # and scheduler with both the sequencer and a lower-priority task ready.
        self.store(POSTER+8, 17)
        self.store(POSTER+48, POSTER)
        cpu.mem_write(POSTER+60, bytes((128, 1)))
        cpu.mem_write(POSTER+73, bytes([2]))
        cpu.reg_write(UC_ARM_REG_R0, POSTER)
        cpu.reg_write(UC_ARM_REG_R1, 1)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.run_to(0x800009ed, SWITCH)
        v.require(self.load(CURRENT) == POSTER and self.load(CURRENT+12) == worker
                  and self.load(self.row) == OWNER, "activation order")

    def timed_wait(self):
        cpu = self.cpu
        saved = cpu.context_save()
        idle = self.set_ready(IDLE, PRIORITY+1)
        worker = RUN+8*17
        self.activate_worker(worker)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_R0, 100)
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.pending = deque([(0x80006f84, (None, None), self.clock), (0x80006e04, (0, DELAY), 0)])
        self.run_to(0xfe3f4500, SWITCH)
        delay_context, delay_lr = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == OWNER and not self.load(worker)
                  and self.load(HEAD) == POSTER+40 and self.load(POSTER+56) == DELAY, "delay queue")
        cpu.context_restore(saved)
        self.pending = deque([(0x80006f84, (None, None), self.clock)])
        self.run_to(0xfe0f0969, SWITCH)
        owner_context, resume = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == IDLE and self.load(SLOT) == OWNER
                  and self.load(HEAD) == POSTER+40 and self.load(POSTER+44) == OWNER+40
                  and self.load(HEAD+4) == OWNER+40 and self.load(OWNER+52) == 1
                  and not self.load(OWNER+56) and not self.load(self.row), "two deadlines")

        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        # The clock readings and interrupt service times are supplied.
        self.call(0x80001bbf, (0, DELAY-1), None, (0x80006f3c, (0, DELAY), 0))
        v.require(self.load(HEAD) == POSTER+40 and not self.load(worker), "early expiry")
        late = self.service_at >= SECOND
        steps = [] if late else [(0x80006f3c, (1, 0), 0)]
        self.call(0x80001bbf, divmod(self.service_at, SECOND), None, *steps)
        v.require(self.load(HEAD) == (0 if late else OWNER+40) and self.load(worker) == POSTER
                  and self.load(self.row) == (OWNER if late else 0), "ready rows")
        self.run_to(0x80000a97, SWITCH)
        v.require(self.load(CURRENT) == POSTER, "worker priority")
        cpu.context_restore(delay_context)
        self.run_to(delay_lr, STOP)
        v.require(not cpu.reg_read(UC_ARM_REG_R0), "delay return")
        if self.expire_during_work:
            self.call(0x80001bbf, (1, 0), None)
            self.call(0x80000a97, (), None)
            v.require(self.load(CURRENT) == POSTER and self.load(self.row) == OWNER
                      and not self.load(HEAD), "timeout while worker runs")
            late = True
        # Isolate the final give. The rest of the device operation and
        # retirement of its ready row are modeled here.
        self.call(0xfe0ee853, (0,), 0, (0xfe3e0314, (), 0), (0xfe3f4140, (), 0))
        v.require(self.load(CURRENT) == POSTER and self.load(self.row) == OWNER
                  and self.load(SLOT+8) == int(late) and not self.load(SLOT), "worker give")
        cpu.mem_write(worker, bytes(8))
        self.run_to(0x80000a97, SWITCH)
        v.require(self.load(CURRENT) == OWNER and self.load(CURRENT+12) == self.row, "sequencer resume")
        cpu.mem_write(idle, bytes(8))
        cpu.context_restore(owner_context)
        self.pending = deque([(LOG, (0x8b, 6, None, 9), 0)] if late else [(0x80006f3c, (0, 0), 0)])
        self.run_to(resume, 0xfe0f0972)
        v.require(cpu.reg_read(UC_ARM_REG_R0) == (9 if late else 0), "wait status")
        self.run_to(0xfe0f0973, 0xfe0f0988)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = [0, 0]
    for now, busy in ((DELAY, False), (SECOND-1, False), (SECOND, False),
                      (SECOND+1, False), (DELAY, True)):
        class Probe(Clocked):
            service_at, expire_during_work = now, busy

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            v.require(r.depth == 17 and not r.load(HEAD), "clocked registration")
            r.finish_start(pixels)
            counts[r.count_at_delete] += 1
        print("PASS:", now, busy, "16 starts, count at deletion", r.count_at_delete)
    v.require(counts == [32, 48], "scheduled overlap coverage")
    print("PASS: 80 verified menus, 32 wakes and 48 timeouts with a give before deletion")
    print("LIMIT: common clock origin, supplied service times, task records and context restores.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
