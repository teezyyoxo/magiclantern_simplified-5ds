# SPDX-License-Identifier: GPL-2.0-or-later
"""V53. Exercise the device and FpgaDMA task bodies on the sequencer's timer list."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP, Replay
from test_startup_clocked import (CURRENT, FLAGS, HEAD, LOG, OWNER, POSTER, PRIORITY, RUN,
                                  SLOT, SWITCH, TIMER, Clocked, bundle, stock, v, verify_v33)
from test_startup_device_wait import Measured, SEQ, words
from test_startup_fpga import BASE, CODE, FLAG, GPIO, IRQ, POOL, PORT, REQUESTS, WAIT
from test_startup_timeline import ARM, DMA, NEXT, NOW

QUEUE, RINGS, EVENT = 0x350000, 0x350100, 0x350500
COMMAND, FREE, IDLE = QUEUE, QUEUE+44, DMA+256
NORMAL, CLEANUP, RETIRE, FOLLOW = 0xfe0f0969, 0xfe0f0988, 0xfe3f4140, 0xfe3df180
HANDLERS = ((270, IRQ), (222, 0xfe3dfdd7), (186, 0xfe3e0001))
VENEERS = (0xfe3f42a0, 0xfe3f42e8, 0xfe3f4368, 0xfe3f43c8, 0xfe3f43d0, 0xfe3f4470,
           0xfe3f4490, 0xfe3f44a8, 0xfe3f4124)
NATIVE = [(pc, pc+4) for pc in VENEERS] + [
    (0xfe3f4128, 0xfe3f412e), (0x229e, 0x22d2), (0x1b78, 0x1b7c), (0x1ba0, 0x1bac), (0x1bb8, 0x1bbc),
    (0x2cc4, 0x2cfc), (0x2d38, 0x2d6e), (0x2da4, 0x2e26), (0x2ea6, 0x2f04),
    (0x31d6, 0x3224), (0x800020f0, 0x8000215e), (0x800021a4, 0x80002232),
    (0x80004fd0, 0x80005096), (0x800050d0, 0x8000524c), (0x8000a3b0, 0x8000a4ca),
    (0xfe3df180, 0xfe3df1fc), (0xfe3df14c, 0xfe3df180), (0xfe3df0c0, 0xfe3df104),
    (0xfe3ddf06, 0xfe3ddf32), (0xfe3de040, 0xfe3de072)]
# Controller latency, absolute arrival of interrupt 186, observed stop in ms,
# completed queued requests and the result of the final 100 ms take.
CASES = {
    "early": (2, 11, 42, 19, 0),
    "during": (1, 50, 50, 19, 0),
    "quiet": (1, None, 121, 19, 9),
    "inside": (42, None, 982, 19, 9),
    "fifth": (42, None, 1000, 16, None),
    "final": (43, None, 1000, 19, None),
    "signal": (43, 950, 950, 19, 0),
    "transfer": (48, None, 1000, 18, None),
}


class Pipeline(Clocked):
    running_dma = False

    def step(self, cpu, pc, size, data):
        if not self.running_dma:
            return super().step(cpu, pc, size, data)
        if pc in (SWITCH, CLEANUP, RETIRE):
            cpu.emu_stop()
            return
        if pc == FOLLOW:
            v.require(self.load(CURRENT) == DMA and self.take is not None and self.load(FLAG) == 1
                      and self.load(EVENT+8) == 32 and self.load(HEAD) == OWNER+40
                      and self.load(self.row) == OWNER and not self.load(SLOT), "follow-up order")
            self.followed = True
        if pc == WAIT:
            v.require(self.registrations == len(HANDLERS), "missing handler")
            v.require(self.next_irq is None and self.load(PORT+20) == 3, "controller start")
            self.next_irq = self.now+self.interval
        if pc == 0xfe3dde86:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 10, "read delay")
            self.delays += 1
        if pc == 0xfe3de23c:
            v.require(self.load(FREE+16) >> 16 == (30 if self.finishes else 31), "record overlap")
            self.minimum = min(self.minimum, self.load(FREE+16) >> 16)
        if pc == 0xfe3df90c:
            ptr = self.load(cpu.reg_read(UC_ARM_REG_SP)+20)
            i = len(self.finishes)
            v.require(i < 19 and ptr == POOL+i*16 and self.load(COMMAND+16) == 32
                      and self.load(FREE+16) == 32+(31 << 16), "dequeue")
            pair = self.load(ptr+4)
            v.require((self.load(ptr), pair & 65535, pair >> 16) == REQUESTS[i]
                      and self.load(ptr+8) == 0xfe3dd5d5, "request contents")
        if pc == 0xfe3de2a2:
            self.finishes.append(self.now)
        if pc == 0xfe3e0798:
            self.take = cpu.reg_read(UC_ARM_REG_R0)
        if pc == 0xfe3e07a4:
            v.require(self.load(EVENT+8) & 32 and not self.load(FLAG), "event before flag")
        if pc == 0xfe0f0972:
            self.wait = cpu.reg_read(UC_ARM_REG_R0)
        if pc == 0x1b90:
            i = len(self.rings)
            v.require(i < 5 and cpu.reg_read(REGS[0]) == (128 if i < 2 else 32), "ring allocation")
            self.rings.append(RINGS+128*i)
            self.pending.append((pc, (), self.rings[-1]))
        elif pc == NOW:
            self.pending.append((pc, (None, None), self.clock))
        elif pc in (ARM, NEXT):
            # DryOS maintains deadlines in RAM. Only the board timer is absent.
            self.pending.append((pc, (), 0))
        elif pc == 0xfe3f4378:
            v.require(self.registrations < len(HANDLERS), "extra handler")
            line, handler = HANDLERS[self.registrations]
            self.pending.append((pc, (None, line, handler, 0), 0))
            self.registrations += 1
        elif pc in self.supplied:
            self.pending.append((pc, *self.supplied[pc]))
        Replay.step(self, cpu, pc, size, data)

    def clock(self, seconds, ns):
        self.store(seconds, self.now//1000)
        self.store(ns, self.now % 1000 * 1000000)
        return 0

    def launch_dma(self, name, priority, stack, entry, arg):
        v.require(not self.load(RUN+8*21) and self.load(FREE+16) == 32+(32 << 16)
                  and self.load(COMMAND+16) == 32 and self.load(BASE+24), "initial queues")
        self.set_ready(DMA, priority)
        self.cpu.mem_write(DMA+60, bytes((128, 1)))
        return 0x170

    def init_objects(self):
        cpu = self.cpu
        for page in (0xd4013000, 0xd20b0000, 0xd209f000, 0xc8040000, 0xd2090000, 0xd20bf000, PORT, 0x22000, QUEUE):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        self.copy(BASE, 0xfeeaa720+BASE-0x4000, 0xc4)
        self.store(GPIO, 1 << 16)
        self.store(0xd209066c, 1)
        # Isolated queue and event tables. Keep the live outer semaphore
        # and extend its free list for the five device objects and one wrapper.
        for table, count, first, n, stride, mark in (
                (0x5d38, 0x46b4, SLOT+24, 6, 24, 0xff0000),
                (0x5d50, 0x46bc, QUEUE, 5, 44, 255), (0x5d44, 0x46b8, EVENT, 1, 24, 255)):
            if table != 0x5d38:
                self.store(table, first)
            self.store(count, n+int(table == 0x5d38))
            cpu.mem_write(table+4, words(first, first+stride*(n-1)))
            for i in range(n):
                record = first+i*stride
                cpu.mem_write(record, words(record-stride if i else 0, record+stride if i+1 < n else 0))
                self.store(record+(20 if stride == 24 else 40), mark)

    def start_task(self, task):
        cpu = self.cpu
        if task in self.task_contexts:
            context, resume = self.task_contexts.pop(task)
            cpu.context_restore(context)
            return resume
        v.require(task == DMA and not self.dma_started, "unexpected task")
        self.dma_started = True
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
        return 0xfe3df7c7

    def execute_slice(self, entry, stop=STOP):
        self.cpu.emu_start(entry, stop, count=100000)
        pc = self.cpu.reg_read(UC_ARM_REG_PC)
        v.require(pc in (stop, SWITCH, CLEANUP, FOLLOW, RETIRE) and not self.pending, "execution boundary")
        return pc

    def inject(self, pc, *args):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        for reg, val in zip(REGS, args):
            cpu.reg_write(reg, val)
        return self.execute_slice(pc)

    def advance_clock(self):
        # At each idle boundary service the earliest input or kernel timer.
        # The profiles avoid an interrupt coinciding with a timer deadline.
        head = self.load(HEAD)
        v.require(head and head in [t+40 for t in (POSTER, DMA, OWNER)], "no timer")
        due = self.load(head+12)*1000 + self.load(head+16)//1000000
        times = [n for n in (due, self.next_irq, self.signal_at) if n is not None]
        v.require(min(times) > self.now and times.count(min(times)) == 1, "ambiguous deadline")
        self.now = min(times)
        if self.now == due:
            self.inject(0x80001bbf, self.now//1000, self.now % 1000*1000000)
        else:
            self.store(CURRENT+4, 1)
            if self.now == self.signal_at:
                self.signal_at = None
                self.inject(0xfe3e0001)
            else:
                self.next_irq = None
                self.store(PORT+16, 1)
                read = 1+self.retries
                value = 17 if self.interrupts == read else 0xb0b if self.interrupts == read+19 else 0
                self.store(PORT+52, value << 8)
                self.inject(IRQ)
                self.interrupts += 1
            self.store(CURRENT+4, 0)
        self.inject(0x80000a97)

    def run_tasks(self):
        cpu = self.cpu
        self.task_contexts = {OWNER: (cpu.context_save(), NORMAL)}
        self.set_ready(IDLE, PRIORITY+1)
        self.activate_worker(RUN+8*17)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        self.task_contexts[POSTER] = (cpu.context_save(), 0xfe0ee853)
        self.running_dma = True
        for _ in range(240):
            task = self.load(CURRENT)
            self.selected = task
            if task == IDLE:
                self.advance_clock()
                continue
            pc = self.execute_slice(self.start_task(task))
            if pc == SWITCH:
                self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
            elif pc == RETIRE:
                # The task exit service is supplied. Remove its ready row and
                # let the scheduler choose between the two remaining tasks.
                v.require(task == POSTER and self.load(FLAG) == 1 and not self.load(SLOT), "outer give")
                cpu.mem_write(RUN+8*17, bytes(8))
                self.inject(0x80000a97)
            else:
                v.require(pc == CLEANUP, "unexpected return")
                self.verify_stop()
                raise Measured
        raise AssertionError("task switch limit")

    def verify_stop(self):
        self.summary = (self.now, len(self.finishes), self.take)
        v.require(self.summary == CASES[self.profile_name][2:] and self.load(SEQ+32) == 0x106080
                  and self.finishes == [self.interval*(i+3+self.retries)+10*self.retries
                                       for i in range(len(self.finishes))]
                  and self.interrupts == 2+self.retries+len(self.finishes) and self.delays == self.retries
                  and len(self.rings) == 5 and self.minimum == self.load(BASE+0x30) == 30,
                  "transaction timing")
        if self.take is None:
            v.require(not self.followed and self.wait == 9 and self.load(SLOT+20) & 0xffffff == 0xff0000
                      and not self.load(FLAG) and not self.load(EVENT+8) & 32, "startup first")
            if len(self.finishes) == 19:
                v.require(self.load(SLOT+72) == POSTER and self.load(HEAD) == POSTER+40
                          and self.next_irq is None, "final take pending")
            else:
                v.require(self.load(SLOT+24) == DMA and self.load(SLOT+144) == POSTER
                          and self.load(HEAD) == DMA+40 and self.next_irq > self.now, "transfer pending")
        else:
            v.require(self.followed and self.wait == 0 and self.load(EVENT+8) == 32
                      and self.load(FREE+16) == 32+(32 << 16)
                      and self.load(COMMAND+16) == 32 and self.load(FLAG) == 1
                      and self.load(SLOT+20) & 0xffffff == 0xff0000
                      and self.load(HEAD) == DMA+40 and self.load(SLOT+24) == DMA,
                      "controller follow-up")

    def blocked(self):
        self.retries = 4 if self.profile_name == "fifth" else 0
        self.registrations = self.delays = 0
        self.minimum = 32
        self.followed = False
        self.interval, self.signal_at = CASES[self.profile_name][:2]
        self.take = self.wait = self.next_irq = None
        self.interrupts = self.now = 0
        self.dma_started = False
        self.finishes, self.rings = [], []
        self.supplied = {pc: ((), 0) for pc in (LOG, 0xfe516b2a, 0xfe46587a, 0xfe3ddcc2,
                                                0xfe3ddd88, 0xfe3ddc38, 0xfe3ddc00, 0xfe52a4cc, 0xfe52a552)}
        self.supplied[0xfe3f44e8] = ((None, None, None), self.copy)
        self.supplied[0xfe3f4400] = ((292,), QUEUE+0x800)
        self.supplied[0xfe50f32e] = ((), 0)
        self.supplied[0xfe465c12] = ((None, 4, 0xfe3e02af, 0), 0)
        self.supplied[0xfe3f4360] = ((None, 21, 0, 0xfe3df7c7, 0), self.launch_dma)
        self.init_objects()
        original = self.code
        steps = {*self.supplied, NOW, NEXT, ARM, 0x1b90, 0xfe3f4378}
        self.code = [(lo, hi) for lo, hi in original if not any(lo <= pc < hi for pc in steps)]
        try:
            with self.allow(*CODE, *TIMER, *NATIVE):
                self.run_tasks()
        finally:
            self.running_dma = False
            self.code = original


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    pending = completed = 0
    for label in CASES:
        class Probe(Pipeline):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and not r.completions and len(r.capture) == 1,
                          "stage advanced")
                pending += int(r.take is None)
                completed += int(r.followed)
            else:
                raise AssertionError("missing cleanup observation")
        print("PASS:", label, "16 starts, cleanup ms, transactions, final take", r.summary)
    v.require((pending, completed) == (48, 80), "schedule coverage")
    print("PASS: 128 cleanups, 48 with device work pending and 80 with follow-up started")
    print("LIMIT: supplied clock, interrupts, task records, context restores and other services.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
