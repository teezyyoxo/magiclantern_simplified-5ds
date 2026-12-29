# SPDX-License-Identifier: GPL-2.0-or-later
"""V59. Schedule the two initializer calls with one queue table and clock."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP, Replay
from test_startup_guard_order import INIT, REGISTER, Timed
from test_startup_drain import BLOCK, EXTRA, MORE, REFERENCE, SAMPLE, VERDICT
from test_startup_fpga import POOL, REQUESTS, WAIT as CONTROLLER
from test_startup_pipeline import (BASE, CLEANUP, CURRENT, DMA, EVENT, FLAG, FOLLOW, HANDLERS, HEAD, IDLE,
                                   IRQ, PORT, POSTER, QUEUE, RUN, SLOT, SWITCH,
                                   Measured, Pipeline, bundle, stock, v, verify_v33, words)
from test_startup_report import Report
from test_startup_resample import ACQUIRE, ARM_TIMER, CANCEL, CODE, COUNT, END, RELEASE, TIMER
from test_startup_queue import Q
from test_startup_traffic import FILE_THREAD
from test_startup_registration import Dispatch, WAIT

FIRST, SECOND, WORKER = Q+48*44, Q+53*44, DMA+0x200
RETURN = 0xfe2f2068
# First controller latency, FileMgr delay before its flag read and
# subsequent controller latency. All are supplied milliseconds.
CASES = {"later": (43, 4, 43), "skip": (47, 88, 47), "sooner": (43, 1, 43),
         "fixed": (47, 3, 47), "repeat": (47, 3, 2), "edge": (47, 42, 2)}


class Overlap(Exception):
    pass


class AtEntry(Exception):
    pass


class Concurrent(Timed):
    later = False
    sleeping = False
    reporting = False

    def init_objects(self):
        super().init_objects()
        self.interval = self.slow
        self.activated_second = self.collision = False
        self.samples = 0
        self.requests_seen = []
        self.timers, self.repeated_handlers = [], []
        # Use the native reference count operations in both tasks.
        self.code = [*self.code, *CODE]
        del self.supplied[ACQUIRE], self.supplied[RELEASE]
        self.supplied[0xfe3f3daa] = ((), 0)
        self.supplied[ARM_TIMER] = ((4000, 0xfe3ddbe3, 0xfe3ddbe3, 0), 49)
        self.supplied[CANCEL] = ((49,), 0)
        self.supplied[0xfe3f44c8] = ((SAMPLE,), 0)
        self.supplied[0xfe465788] = ((), 0)
        cpu = self.cpu
        saved = cpu.context_save()
        self.copy(0x5c78, 0xfeeaa720+0x5c78-0x4000, 4)
        with self.allow((0xfe0efa06, 0xfe0efa0c), (0xfe54d0a4, 0xfe54d0aa)):
            cpu.emu_start(0xfe0efa07, 0xfe0efa0c, count=20)
        v.require(self.load(0x5c78) == 0xfe0eef6b and not self.load(0x4548), "registered handler")
        cpu.context_restore(saved)
        # Keep slots 0–2 at their V46 addresses. Indices 3–47 are
        # reserved in this sparse fixture and never join the free list.
        self.store(0x5d50, Q)
        for table, count, first, n, stride, index, mark in (
                (0x5d38, 0x46b4, SLOT+24, 14, 24, 1, 0xff0000),
                (0x5d50, 0x46bc, FIRST, 10, 44, 48, 255),
                (0x5d44, 0x46b8, EVENT, 2, 24, 0, 255)):
            self.store(count, n+index)
            cpu.mem_write(table+4, words(first, first+stride*(n-1)))
            for i in range(n):
                obj = first+stride*i
                cpu.mem_write(obj, words(obj-stride if i else 0, obj+stride if i+1 < n else 0))
                self.store(obj+stride-4, mark)
        # Leave the free FileMgr slot in sequence between DMA groups.
        self.store(FIRST+4*44+4, Q+88)
        cpu.mem_write(Q+88, words(FIRST+4*44, SECOND))
        self.store(SECOND, Q+88)

    def run_stage(self, start):
        if self.received != [0]:
            return super().run_stage(start)
        with self.allow(*WAIT):
            self.run_to(start, 0xfe0f0968)
            tail, self.pending = self.pending, deque()
            self.observations, self.sample_posts, self.trace = [], [], []
            self.profile_name = "final"
            self.slow, self.gap, self.fast = CASES[self.name59]
            try:
                self.blocked()
            except Measured:
                self.pending = tail
            else:
                raise AssertionError("missing cleanup")
        self.tail_started = True
        Dispatch.run_stage(self, CLEANUP | 1)

    def step(self, cpu, pc, size, data):
        if self.reporting:
            if pc == SWITCH:
                cpu.emu_stop()
                return
            return Replay.step(self, cpu, pc, size, data)
        if self.in_constructor and pc == INIT:
            # Unwind the outer emulator call before resuming task slices.
            raise AtEntry
        if self.running_dma and pc == 0xfe3df90c:
            address = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
            index = len(self.requests_seen) % 19
            pair = self.load(address+4)
            args = self.load(address), pair & 65535, pair >> 16
            v.require(address == POOL+16*index and args == REQUESTS[index]
                      and self.load(address+8) == 0xfe3dd5d5, "request contents")
            self.requests_seen.append(args)
            return
        if self.running_dma and not self.later:
            if pc == 0xfe3de23c:
                self.minimum = min(self.minimum, self.load(FIRST+60) >> 16)
                return
        if not self.later or not self.running_dma:
            return super().step(cpu, pc, size, data)
        task = self.load(CURRENT)
        if pc in (INIT, 0xfe3e032a, 0xfe3e03f2, 0xfe3e0798, 0xfe3e07a4, FOLLOW):
            self.trace.append((pc, self.now, task, self.load(FLAG)))
        if pc == 0xfe3e0798:
            v.require(cpu.reg_read(REGS[0]) == 9, "final take")
        if pc == 0xfe3dfda2 and not self.activated_second:
            self.activated_second = True
            cpu.emu_stop()
            return
        if pc == FOLLOW:
            self.sampling = True
            self.copy(SAMPLE, REFERENCE, 292)
            return
        if pc == CONTROLLER and self.next_irq is not None:
            self.collision = True
            raise Overlap
        if pc in (ARM_TIMER, CANCEL):
            self.timers.append((pc, self.now))
        if pc == END and self.samples == 512:
            cpu.emu_stop()
            return
        if pc == VERDICT:
            self.samples += 1
        if 0xfe3df12e <= pc < 0xfe3df148 or 0xfe3df1ea <= pc < 0xfe3df1f2:
            return
        if pc == 0xfe3e07a0:
            self.sample_posts.append((self.now, task, cpu.reg_read(REGS[0]),
                                      cpu.reg_read(REGS[1]), self.load(COUNT)))
        if pc == 0xfe3e07a4:
            return
        if pc == 0x1b90 and len(self.rings) >= 5:
            self.rings.append(QUEUE+0xa00+128*(len(self.rings)-5))
            self.pending.append((pc, (), self.rings[-1]))
            return Replay.step(self, cpu, pc, size, data)
        if pc == 0xfe3f4378 and self.registrations == 3:
            self.repeated_handlers.append(tuple(cpu.reg_read(reg) for reg in REGS[1:3]))
            self.pending.append((pc, (), 0))
            return Replay.step(self, cpu, pc, size, data)
        if pc == 0xfe3de23c:
            return
        if pc == 0xfe3de2a2:
            self.finishes.append(self.now)
            return
        if pc == 0xfe3e0798:
            return
        Pipeline.step(self, cpu, pc, size, data)

    def launch_dma(self, name, priority, stack, entry, arg):
        if not self.later:
            self.set_ready(DMA, priority)
            self.cpu.mem_write(DMA+60, bytes((128, 1)))
            return 0x170
        v.require(not self.load(RUN+8*priority) and self.load(SECOND+44+16) == 32+(32 << 16),
                  "second task")
        self.store(WORKER+8, priority)
        self.store(WORKER+48, WORKER)
        self.cpu.mem_write(WORKER+73, bytes([2]))
        self.cpu.mem_write(WORKER+60, bytes((128, 1)))
        self.task_contexts[WORKER] = (self.cpu.context_save(), 0xfe3df7c7)
        return 0x171

    def verify_stop(self):
        Pipeline.verify_stop(self)
        self.device_code = [*self.code, *EXTRA, *MORE]

    def proceed(self):
        cpu = self.cpu
        v.require(cpu.reg_read(UC_ARM_REG_PC) == INIT and not self.pending
                  and self.load(CURRENT) == FILE_THREAD, "FileMgr entry")
        v.require(self.load(0x5d50) == Q and self.load(HEAD) == POSTER+40
                  and self.observations == [(INIT, 0, 0), (0xfe3e032a, 0, 0),
                                            (REGISTER, 1000, 0), (0xfe2f2062, 1000, 0)],
                  "pending worker and FileMgr")
        self.in_constructor = False
        self.running_dma = self.later = True
        self.code = self.device_code
        self.saved_file = cpu.context_save()
        self.interval = self.fast
        self.sampling = False
        # Run a real timed delay on a separate stack, charging the
        # supplied FileMgr time just before executing the guard.
        self.sleeping = True
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-24576)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(REGS[0], self.gap)
        try:
            self.schedule()
            self.before_end = self.samples, self.now, self.load(COUNT)
            if len(self.sample_posts) == 2:
                self.complete()
        except Overlap:
            pass
        self.check_schedule()

    def check_schedule(self):
        t = 21*self.slow+100
        g = 1000+self.gap
        duplicate = self.name59 in ("repeat", "edge")
        overlap = self.name59 in ("sooner", "fixed")
        early = duplicate or overlap
        handle = 0x5e0004 if early else 0x1e0002
        worker = WORKER if early else DMA
        start = [(INIT, g, FILE_THREAD, int(not early)),
                 (0xfe3e032a if early else 0xfe3e03f2, g, FILE_THREAD, int(not early))]
        original = [(0xfe3e0798, t, POSTER, 0), (0xfe3e07a4, t, POSTER, 0),
                    (FOLLOW, t, worker, 1)]
        expected = start+original if early else original+start
        posts = [(t, POSTER, handle, 32, 1)]
        if duplicate:
            second = g+21*self.fast+100
            expected.extend([(0xfe3e0798, second, FILE_THREAD, 1),
                             (0xfe3e07a4, second, FILE_THREAD, 1)])
            posts.append((second, FILE_THREAD, handle, 32, 2))
            v.require(self.before_end == ((19 if self.name59 == "repeat" else 32), second, 2)
                      and self.samples == 512 and self.now == 2623 and not self.load(EVENT+32)
                      and self.load(CURRENT) == WORKER and not self.next_irq, "combined sweep")
            v.require(self.finishes[19:] == [g+2*i for i in range(3, 22)],
                      "second transactions")
        elif overlap:
            v.require(self.now == t and self.next_irq == (1044 if g == 1001 else 1097)
                      and self.load(EVENT+32) == 32 and self.load(CURRENT) == WORKER,
                      "pending controller")
        else:
            v.require(self.now == g and self.load(EVENT+8) == 32
                      and self.load(CURRENT) == FILE_THREAD, "skipped setup")
        v.require(len(self.requests_seen) == (38 if duplicate else 19), "queue traffic")
        v.require(self.trace == expected and self.sample_posts == posts and self.collision == overlap
                  and self.load(FLAG) == 1 and self.load(BASE+24) == handle, "startup posts")
        v.require(self.activated_second == early and len(self.rings) == (10 if early else 5)
                  and self.repeated_handlers == (list(HANDLERS) if early else [])
                  and self.load(EVENT) == (DMA if early else 0) and self.load(0x5d50) == Q,
                  "shared object ownership")
        v.require(self.load(COUNT) == 1 and self.load(TIMER) == 0xffffffff
                  and self.timers[-1] == (CANCEL, t) and self.load(0x4548) == 1
                  and self.cpu.mem_read(POSTER+73, 1) == bytes([2]), "activity and suspension")

    def advance_clock(self):
        if not self.later:
            return super().advance_clock()
        head = self.load(HEAD)
        v.require(head in [task+40 for task in (POSTER, DMA, FILE_THREAD, WORKER)], "timer head")
        due = self.load(head+12)*1000 + self.load(head+16)//1000000
        if self.sampling and self.next_irq is None:
            v.require(self.load(BLOCK) == SAMPLE and self.now+1 < due, "sample block timing")
            self.now += 1
            self.store(CURRENT+4, 1)
            self.store(BLOCK+20, 1)
            self.inject(0xfe3dfdd7)
            self.store(CURRENT+4, 0)
        elif self.next_irq is None or due < self.next_irq:
            self.now = due
            self.inject(0x80001bbf, self.now//1000, self.now % 1000*1000000)
        else:
            v.require(due != self.next_irq, "coincident events")
            self.now, self.next_irq = self.next_irq, None
            self.store(CURRENT+4, 1)
            self.store(PORT+16, 1)
            value = 17 if self.interrupts == 22 else 0xb0b if self.interrupts == 41 else 0
            self.store(PORT+52, value << 8)
            self.inject(IRQ)
            self.interrupts += 1
            self.store(CURRENT+4, 0)
        self.inject(0x80000a97)

    def complete(self):
        cpu = self.cpu
        # FileMgr remains at the constructor return while the already
        # requested controller interrupts finish the active sample.
        for _ in range(1100):
            v.require(self.load(CURRENT) == FILE_THREAD, "file activity")
            self.advance_clock()
            v.require(self.load(CURRENT) == WORKER, "sampling activity")
            pc = self.execute_slice(self.start_task(WORKER), END)
            if pc == END:
                return
            v.require(pc == SWITCH, "controller wait")
            self.task_contexts[WORKER] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
        raise AssertionError("sampling limit")

    def schedule(self):
        cpu = self.cpu
        task = FILE_THREAD
        pc = self.execute_slice(0xfe3f4500)
        for _ in range(320):
            if pc == SWITCH:
                self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            elif pc == 0x1da4:
                self.reporting = True
                Report.report(self)
                self.reporting = False
                v.require(not self.load(RUN+8*17) and self.load(0x4548) == 1, "suspended poster")
            elif pc == STOP and self.sleeping and task == FILE_THREAD:
                self.sleeping = False
                cpu.context_restore(self.saved_file)
                pc = self.execute_slice(INIT | 1, RETURN if self.load(FLAG) else 0xfe3dfda2)
                continue
            elif pc == 0xfe3dfda2:
                self.task_contexts[FILE_THREAD] = (cpu.context_save(), pc | 1)
                v.require(self.inject(0x800009ed, WORKER, 1) == SWITCH
                          and self.load(CURRENT) == WORKER, "worker activation")
            elif pc == RETURN:
                break
            else:
                raise AssertionError("unexpected task return")
            for _ in range(8):
                if self.load(CURRENT) != IDLE:
                    break
                self.advance_clock()
            else:
                raise AssertionError("idle limit")
            task = self.load(CURRENT)
            entry = self.start_task(task)
            if task == WORKER and entry == 0xfe3df7c7:
                cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
                cpu.reg_write(UC_ARM_REG_SP, STACK-28672)
            stop = RETURN if task == FILE_THREAD and not self.sleeping else STOP
            pc = self.execute_slice(entry, 0x1da4 if task == POSTER else stop)
        else:
            raise AssertionError("schedule limit")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for name in CASES:
        class Probe(Concurrent):
            name59 = name

        for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except AtEntry:
                r.proceed()
                runs += 1
            else:
                raise AssertionError("missing second constructor")
        print("PASS:", name, "2 starts, sample post times", [p[0] for p in r.sample_posts],
              "overlap", r.collision, "samples", r.samples)
    v.require(runs == 12, "concurrent coverage")
    print("PASS: 12 concurrent starts, 16 startup sample posts, 4 combined sweeps")
    print("LIMIT: controlled services, clock, interrupt and task timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
