# SPDX-License-Identifier: GPL-2.0-or-later
"""V60. Execute both DMA task creations and handler registrations in one startup."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_concurrent import (BASE, BLOCK, CANCEL, CONTROLLER, COUNT, CURRENT, EVENT,
                                     EXTRA, FILE_THREAD, FLAG, FOLLOW, HANDLERS, HEAD, IDLE, INIT,
                                     MORE, PORT, POSTER, RETURN, SAMPLE, SECOND, SLOT,
                                     SWITCH, AtEntry, Concurrent, Report, bundle, stock,
                                     v, verify_v33, words)
from test_startup_traffic import MANAGER
from test_startup_tuning import CODE as NAMES, NAME, REGISTER, REGISTRY, TRIGGER
from test_startup_vectors import BIND, VECTOR, Vectors

CREATE, TITLE, ENTRY = 0xfe3f4360, 0xfe3dffac, 0xfe3df7c7
ONE, TWO = FILE_THREAD+84, FILE_THREAD+168
STACKS, TABLE = 0x360000, 0x364000
FACTORY = [(CREATE, CREATE+4), (0x227c, 0x229e)]
# Initial latency, initial readiness misses, next latency, sampling latency (ms).
# The 45 ms tie between a timer and a controller reply has no assumed order.
LIMITS = ("full", "stack")
FIXED = {str(ms): (ms, 0, ms, ms) for ms in (43, 44, 46, 47)}
CASES = {**FIXED, "full": FIXED["47"], "stack": FIXED["47"], "queued": (38, 4, 38, 38)}
SEM = SLOT+7*24
INC, DEC = 0xfe3ddc46, 0xfe3ddc0e


class Diagnostic(Exception):
    """Stop before a supplied diagnostic would have to choose how to continue."""


class Workers(Vectors, Concurrent):
    name59 = "fixed"  # Enter V59's final wait. Replace the timings in init_objects.
    installed = sampling = False

    def allocate_record(self, size):
        address = self.next_record
        self.next_record += (size+3) & ~3
        v.require(0 < size <= 256 and self.next_record <= TABLE+4096, "registry space")
        return address

    def install_table(self):
        # V58 registration fixture moved clear of the FileMgr objects.
        self.installed = True
        self.cpu.mem_map(TABLE, 4096)
        self.store(REGISTRY+4, TABLE)
        self.store(REGISTRY+8, 0xfe3f4531)
        self.store(TABLE, self.load(0xb010))
        self.store(TABLE+8, 1)
        self.store(TABLE+12, 17)
        self.next_record = TABLE+128
        self.code = [(a, b) for a, b in self.code if not a <= 0xfe3f4510 < b] + NAMES
        del self.supplied[REGISTER]
        self.supplied[0xfe3f4510] = ((None,), self.allocate_record)

    def init_objects(self):
        super().init_objects()
        self.interval, self.retries, self.second, self.sample_ms = self.latencies
        self.value = 0
        self.joint = None
        self.diagnostic = None
        cpu = self.cpu
        self.setup_lines()
        self.code += FACTORY
        del self.supplied[CREATE]
        self.created, self.starts, self.binds, self.allocations = [], [], [], []
        self.old_records, self.new_records, self.declared = [], [], []
        self.calls, self.sweeps, self.posts, self.counts = [], [], [], []
        self.guard = []
        # Extend V46's linked free list. Preserve the live manager and the
        # FileMgr slot between the two DMA records. Supply only stack space.
        v.require(self.load(0x467c) == MANAGER and self.load(0x4680) == FILE_THREAD
                  and self.load(0x4684) == FILE_THREAD and self.load(0x5c74) == 8192,
                  "original task pool")
        cpu.mem_map(STACKS, 0x4000)
        self.store(0x46b0, 4)
        cpu.mem_write(0x4680, words(ONE, TWO))
        cpu.mem_write(ONE, words(0, FILE_THREAD))
        cpu.mem_write(FILE_THREAD, words(ONE, TWO))
        cpu.mem_write(TWO, words(FILE_THREAD, 0))
        if self.profile == "full":
            self.store(0x46b0, 3)
            self.store(0x4684, FILE_THREAD)
            self.store(FILE_THREAD+4, 0)
        for i, task in enumerate((ONE, TWO), 3):
            self.store(task+64, i)
            cpu.mem_write(task+73, b"\xff")

    def start_task(self, task):
        if task not in (ONE, TWO) or task in self.task_contexts:
            return super().start_task(task)
        cpu = self.cpu
        v.require(task == (ONE, TWO)[len(self.starts)] and self.load(task+8) == 21
                  and self.load(task+12) == ENTRY and self.load(task+16) == 0
                  and self.load(task+28) == STACKS+8192*len(self.starts)
                  and self.load(task+32) == 8192 and self.load(task+36) == TITLE, "DMA record")
        self.starts.append(task)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, self.load(task+28)+8192)
        # Restore the stack top and run the DryOS entry trampoline.
        return 0x80001723

    def step(self, cpu, pc, size, data):
        if not self.running_dma or self.reporting:
            return super().step(cpu, pc, size, data)
        if pc == 0xfe3dd97a and self.joint:
            cpu.emu_stop()
            return
        if pc in (0x1da4, 0xfe54d084) and self.load(CURRENT) == FILE_THREAD:
            self.diagnostic = (pc, cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(REGS[2]), self.now)
            raise Diagnostic
        if pc == 0xfe3e0324:
            self.guard.append((self.now, self.load(CURRENT), self.load(FLAG)))
        if pc == INIT and not self.installed:
            self.install_table()
            self.supplied[0xfe3f4520] = ((None,), self.free_value)
        if pc == CREATE:
            v.require(tuple(cpu.reg_read(r) for r in REGS) == (TITLE, 21, 0, ENTRY)
                      and not self.load(cpu.reg_read(UC_ARM_REG_SP)), "DMA arguments")
        if pc == 0x80001e62:
            stack = 0 if self.profile == "stack" and self.later else STACKS+8192*len(self.created)
            self.allocations.append(stack)
            self.pending.append((pc, (0, 8192), stack))
            return Replay.step(self, cpu, pc, size, data)
        if pc == 0xfe3dfda2:
            self.created.append(cpu.reg_read(REGS[0]))
            return
        if pc == BIND:
            line, target = HANDLERS[len(self.binds) % 3]
            v.require(tuple(cpu.reg_read(r) for r in REGS[1:]) == (line, target, 0), "IRQ arguments")
            self.binds.append((line, target))
            self.registrations = (len(self.binds)-1) % 3 + 1
            return
        if pc == REGISTER:
            self.declared.append(tuple(cpu.reg_read(r) for r in REGS[:2]))
        if pc == 0xfe46586a:
            self.new_records.append(cpu.reg_read(REGS[0]))
        if pc == CONTROLLER:
            if self.later:
                self.interval = self.sample_ms if self.sampling else self.second
            if self.sampling:
                self.value = 0
            elif self.load(CURRENT) in (ONE, TWO):
                self.value = 0xb0b if len(self.requests_seen) in (19, 38) else 0
            else:
                ready = self.load(PORT+12) == 18 and self.delays == self.retries
                self.value = 17 if ready else 0
            v.require(self.load(PORT+20) == 3 and cpu.reg_read(REGS[1]) == 1000, "controller wait")
            self.calls.append((self.now, self.load(CURRENT), self.load(PORT+32), cpu.reg_read(REGS[0])))
            if self.next_irq is not None:
                # Keep the first deadline. Execute the second wait without
                # inventing a controller queue or generating another reply.
                self.joint = self.next_irq
                return
        if pc == FOLLOW:
            self.sweeps.append((self.now, len(self.finishes), self.load(COUNT)))
        if pc == 0xfe3e07a0:
            v.require(cpu.reg_read(REGS[0]) == self.load(BASE+24)
                      and cpu.reg_read(REGS[1]) == 32, "current event")
            self.posts.append((self.now, self.load(CURRENT), self.load(COUNT), self.samples))
        if pc in (INC, DEC):
            self.counts.append((self.now, pc, self.load(COUNT)))
        super().step(cpu, pc, size, data)

    def free_value(self, ptr):
        self.old_records.append(ptr)
        return 0

    def advance_clock(self):
        head = self.load(HEAD)
        due = self.load(head+12)*1000 + self.load(head+16)//1000000
        v.require(head and due > self.now, "timer deadline")
        if self.next_irq is None and self.sampling:
            v.require(self.load(BLOCK) == SAMPLE and self.now+1 < due, "block wait")
            self.now += 1
            self.interrupt(222)
        elif self.next_irq is None or due < self.next_irq:
            self.now = due
            self.inject(0x80001bbf, self.now//1000, self.now%1000*1000000)
        else:
            v.require(due != self.next_irq, "coincident deadlines")
            self.now, self.next_irq = self.next_irq, None
            self.store(PORT+16, 1)
            self.store(PORT+52, self.value << 8)
            self.interrupt(270)
            self.interrupts += 1
        self.inject(0x80000a97)

    def interrupt(self, line):
        self.store(CURRENT+4, 1)
        if line == 222:
            self.store(BLOCK+20, 1)
        self.inject(self.load(VECTOR+8*line))
        self.store(CURRENT+4, 0)

    def verify_stop(self):
        ms, misses = self.latencies[:2]
        expected = [(3+i+misses)*ms+10*misses for i in range(19)]
        v.require(self.now == 1000 and self.wait == 9 and self.take is None
                  and self.delays == misses and self.interrupts == 21+misses
                  and self.finishes == expected and self.next_irq is None
                  and self.load(HEAD) == POSTER+40 and self.load(SLOT+72) == POSTER
                  and self.load(EVENT) == ONE and not self.load(FLAG), "initial timeout")
        self.device_code = [*self.code, *EXTRA, *MORE]

    def proceed(self):
        cpu = self.cpu
        v.require(cpu.reg_read(UC_ARM_REG_PC) == INIT and not self.pending
                  and self.load(CURRENT) == FILE_THREAD and self.now == 1000, "FileMgr entry")
        self.in_constructor = False
        self.running_dma = self.later = True
        self.code = self.device_code
        # No extra sleep between the constructor and its guard.
        try:
            self.schedule()
        except Diagnostic:
            pass
        v.require(self.guard == [(0, POSTER, 0), (1000, FILE_THREAD, 0)], "guard reads")
        self.check_registration()
        self.check_result()

    def check_registration(self):
        n = 1 if self.profile in LIMITS else 2
        tasks = [ONE, TWO][:n]
        stacks = [STACKS] if self.profile == "full" else [STACKS, 0 if self.profile == "stack" else STACKS+8192]
        v.require(self.allocations == stacks, "stack requests")
        v.require(self.starts == tasks and self.created == [self.load(t+64)*2 for t in tasks]
                  and len(set(self.created)) == n and self.load(EVENT) == ONE, "DMA identities")
        v.require(self.binds == list(HANDLERS)*n and len(self.rings) == 10, "setup sequence")
        self.check_lines(n)
        v.require(len(self.declared) == len(self.new_records) == 8*n and self.load(TABLE+4) == 8
                  and self.declared[3] == (NAME, TRIGGER) and self.declared == self.declared[:8]*n
                  and self.old_records == (self.new_records[:8] if n == 2 else []), "named registration")
        # Lookup by the original names in the same table. No callback is invoked.
        saved = self.cpu.context_save()
        for (key, target), value in zip(self.declared[:8], self.new_records[-8:]):
            self.store(TABLE+112, 0)
            v.require(self.inject(0xfe304eeb, TABLE, key, TABLE+112) == STOP
                      and self.cpu.reg_read(REGS[0]) == 0 and self.load(TABLE+112) == value
                      and self.load(value) == 0 and self.load(value+4) == target, "lookup after setup")
        self.cpu.context_restore(saved)

    def schedule(self):
        cpu = self.cpu
        task = FILE_THREAD
        pc = self.execute_slice(INIT | 1, RETURN)
        for _ in range(3000):
            if pc == SWITCH:
                self.task_contexts[task] = (cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR))
                if self.joint:
                    self.check_waiters()
                    return
            elif pc == 0x1da4 and task == POSTER:
                self.reporting = True
                Report.report(self)
                self.reporting = False
                v.require(cpu.mem_read(POSTER+73, 1) == b"\x02" and self.load(0x4548) == 1,
                          "first poster suspended")
            elif pc == RETURN and task == FILE_THREAD:
                self.at_return()
                return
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
            stop = RETURN if task == FILE_THREAD else STOP
            pc = self.execute_slice(entry, 0x1da4 if task == POSTER else stop)
        raise AssertionError("schedule limit")

    def at_return(self):
        raise AssertionError("unexpected constructor return")

    def check_waiters(self):
        ms = self.latencies[0]
        first = 21*ms+100
        start, command = (1000, 0xa011101) if ms < 45 else (1000+ms, 0xb000001)
        handle = self.load(BASE+4)
        v.require(self.calls[-2:] == [(start, FILE_THREAD, command, handle),
                                     (first, TWO, 0x7000101, handle)]
                  and self.joint == start+ms > first and self.now == first, "two starts")
        v.require(self.load(CURRENT) == IDLE and self.load(SEM) == FILE_THREAD
                  and self.load(SEM+4) == TWO and self.load(FILE_THREAD+4) == TWO
                  and self.load(TWO) == FILE_THREAD and self.load(HEAD) == FILE_THREAD+40
                  and self.load(FILE_THREAD+44) == TWO+40, "shared semaphore")
        # One controlled success interrupt. Stop at the first take return.
        # No controller data is assigned to either transaction.
        self.now = self.joint
        self.store(PORT+16, 1)
        self.interrupt(270)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == FILE_THREAD and self.load(SEM) == TWO, "first waiter")
        v.require(self.execute_slice(self.start_task(FILE_THREAD), 0xfe3dd97a) == 0xfe3dd97a
                  and self.cpu.reg_read(REGS[0]) == 0 and self.load(HEAD) == TWO+40
                  and self.load(SEM) == self.load(SEM+4) == TWO, "one wake")

    def check_result(self):
        if self.profile in LIMITS:
            free = TWO if self.profile == "stack" else 0
            v.require(self.diagnostic == (0x1da4, 0x20a3, 0xb1, 1000)
                      and self.load(0x4680) == self.load(0x4684) == free
                      and not self.posts and not self.load(FLAG) and not self.load(COUNT)
                      and self.load(HEAD) == POSTER+40, "task capacity")
        elif self.profile in FIXED:
            t = 21*self.latencies[0]+100
            v.require(self.joint == self.now and self.diagnostic is None
                      and self.posts == [(t, POSTER, 1, 0)] and self.sweeps == [(t, 19, 1)]
                      and self.load(COUNT) == 1 and self.load(EVENT+32) == 32
                      and self.timers == [(CANCEL, t)], "pending sampling")
        else:
            v.require(self.diagnostic == (0xfe54d084, 0xfe3de29d, 0x451, 6114)
                      and self.joint is None and self.posts == [(1090, POSTER, 2, 0)]
                      and self.sweeps == [(1114, 19, 1)] and self.samples == 128
                      and self.finishes[19:] == [1114] and self.next_irq == 6144
                      and self.load(SECOND+16) == 32+(1 << 16)
                      and self.load(EVENT+32) == 36 and self.load(COUNT) == 2,
                      "queued request deadline")


def run_pair(cls, data, packets, name, times):
    for pool, thumb, ten, kind in ((True, False, True, 14), (False, True, False, 0)):
        r = cls.__new__(cls)
        r.profile, r.latencies = name, times
        try:
            r.__init__(data, packets, thumb, pool, ten, kind, "last")
        except AtEntry:
            r.proceed()
        else:
            raise AssertionError("missing second constructor")
        yield r


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    starts = binds = 0
    for name, times in CASES.items():
        for r in run_pair(Workers, data, packets, name, times):
            starts += len(r.starts)
            binds += len(r.binds)
        print("PASS:", name, "2 starts, stop ms", r.now, "DMA tasks", len(r.starts),
              "post times", [p[0] for p in r.posts], "diagnostic", r.diagnostic)
    v.require((starts, binds) == (24, 72), "task and handler coverage")
    print("PASS: 14 starts, 24 DMA tasks, 72 interrupt installations and 8 joint waits")
    print("LIMIT: supplied resources, interrupt times and service responses. No board arbitration.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
