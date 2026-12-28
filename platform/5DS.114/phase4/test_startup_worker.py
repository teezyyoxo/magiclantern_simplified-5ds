# SPDX-License-Identifier: GPL-2.0-or-later
"""V38. Run RscMgr message 29, its worker and the registered 10 ms timer."""
from collections import deque
from contextlib import contextmanager
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_PROT_EXEC
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R12,
                               UC_ARM_REG_SP)

from test_dispatch import CURRENT
from test_startup_queue import NATIVE, Q
from test_startup_serial import INSTALL, LINE, SerialStartup, VECTOR
from test_startup_sources import (FIELD, FLAGS, LOG, MASK, OBJECT, PNG, RW, SLOT, STAGE, STOP,
                                  Sources, bundle, expected_pixels, neutral, snapshot, stock,
                                  v, verify_v33, words)

TASK, MACHINE, DATA, MSG = 0x323000, 0x323040, 0x323100, 0x323600
NODES, SCRATCH, WORK_TOP = 0x324000, 0x326000, 0x327000
CLOCK, ACTIVE, FREE, TICK = 0x5c98, 0x5ccc, 0x5cbc, 0x1b
QUEUE, HANDLE, EVENT = Q+44, 0x40004, 0x1d
COUNTERS = 0xc0210000
SETUP = [(0x8000149a, 0x800014a0), (0x80006dfc, 0x80006e00),
         (0xfe0f78ca, 0xfe0f7954), (0xfe0f79c4, 0xfe0f79e8), (0xfe0f7a0c, 0xfe0f7a32),
         (0xfe0f1764, 0xfe0f17ea), (0xfe0f784e, 0xfe0f7868)]
CASES = ("quiet", "burst", "queued", "late", "inflight")
TIMER = [(0xfe0ef79e, 0xfe0ef7a4), (0xfe0ef7ca, 0xfe0ef7ce), (0xfe3f4008, 0xfe3f400c),
         (0x80004d34, 0x80004d5c), (0x80006dec, 0x80006df0), (0xfe0f7848, 0xfe0f784e),
         (0xfe0f786e, 0xfe0f78e4), (0x80006d88, 0x80006d8c), (0x1f74, 0x1f98),
         (0x80006f04, 0x80006f08), (0xfe3339b8, 0xfe3339c6), (0x80006e6c, 0x80006e70),
         (0x80006e50, 0x80006e5a), (0xfe3f3daa, 0xfe3f3db4),
         (0xfe46d760, 0xfe46d7e2), (0xfe46d806, 0xfe46d946), (0xfe46d9ca, 0xfe46da40),
         (0xfe324f98, 0xfe324ff8)]
WORKER = [(STAGE, STAGE+4), (0x25fa, 0x263c), (0x2488, 0x2514), (0x3120, 0x3122),
          (0xfe40f7d6, 0xfe40f8ac), (0xfe40fa7a, 0xfe40fadc), (0xfe14b4f2, 0xfe14b51c),
          (0xfe3f4488, 0xfe3f448c), (0x2444, 0x2458), (0xfe1442d0, 0xfe1442dc)]


class Clock:
    """Drive the stock timer lists and tick handler with externally supplied IRQs."""
    line = None

    def configure_counters(self):
        # Private Unicorn pages. Supply the controller limit and completion
        # of each local timer reset, then check both channel configurations.
        cpu = self.cpu
        cpu.mem_map(COUNTERS, 4096, RW)
        self.store(0x44d8, 0x200)
        writes = []

        def write(cpu, access, addr, size, value, unused):
            v.require(size == 4, "timer write size")
            writes.append((addr-COUNTERS, value & 0xffffffff))

        def read(cpu, access, addr, size, value, unused):
            if self.load(addr) == 0x80000000:
                self.store(addr, 0)

        for hook, callback in ((UC_HOOK_MEM_WRITE, write), (UC_HOOK_MEM_READ, read)):
            cpu.hook_add(hook, callback, begin=COUNTERS, end=COUNTERS+4095)
        cpu.reg_write(UC_ARM_REG_SP, SCRATCH)
        cpu.emu_start(0x8000149b, 0x800014a0, count=500)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x800014a0 and cpu.reg_read(UC_ARM_REG_SP) == SCRATCH
                  and not cpu.reg_read(UC_ARM_REG_R0) and self.load(0x4498) == 0x80001bbf,
                  "kernel deadline callback")
        v.require(self.load(LINE+16) == TICK and self.load(0xd4013074) == 8 and
                  writes == [(base+offset, value) for base, reload in ((256, 9999), (0, 0xffffffff))
                             for offset, value in ((0, 0x80000000), (4, 2), (20, 3),
                                                   (8, reload), (16, 1), (0, 1))], "timer setup")
        for count, ns in ((0, 0), (9999, 1000), (5000, 5000000), (1, 9999000)):
            self.store(COUNTERS+0x10c, count)
            self.call(0xfe0f784f, (), ns)
        self.counter_writes = writes

    def start_clock(self):
        cpu = self.cpu
        context = cpu.context_save()
        cpu.mem_map(NODES, WORK_TOP-NODES, RW)
        self.kernel = bytes(cpu.mem_read(0x80000800, 2048))
        for addr, size in ((0x5c8c, 0x98), (0x4494, 28), (0x5c4c, 4)):
            self.copy(addr, 0xfeeaa720+addr-0x4000, size)
        v.require(self.load(0x5c90) == 1 and not self.load(0x449c), "unexpected initial timers")
        # Execute the clock driver and the two timer pool setup fragments.
        with self.allow(*INSTALL, *TIMER, *SETUP):
            self.configure_counters()
            for begin, end, steps in (
                    (0xfe0ef79e, 0xfe0ef7a4, [(0xfe3f4510, (1600,), NODES)]),
                    (0xfe0ef7ca, 0xfe0ef7ce, [])):
                self.pending = deque(steps)
                cpu.reg_write(UC_ARM_REG_R0, 0)
                cpu.reg_write(UC_ARM_REG_SP, SCRATCH)
                cpu.emu_start(begin | 1, end, count=2000)
                v.require(cpu.reg_read(UC_ARM_REG_PC) == end and not self.pending, "timer setup")
        cpu.context_restore(context)
        v.require(self.load(VECTOR+8*TICK) == 0xfe0f786f and self.load(0x449c) == 0x80004d35
                  and not self.load(0x5c90) and self.load(FREE+4) == NODES
                  and self.load(FREE) == NODES+49*32 and self.load(ACTIVE) == ACTIVE,
                  "wrong timer pool or tick handler")
        self.ticks = 0
        self.ops = []

    @contextmanager
    def ticking(self):
        cpu = self.cpu
        perms = next(p for lo, hi, p in cpu.mem_regions() if lo <= 0x80000000 <= hi)
        cpu.mem_protect(0x80000000, 4096, RW | UC_PROT_EXEC)
        try:
            yield
        finally:
            cpu.mem_protect(0x80000000, 4096, perms)
        v.require(cpu.mem_read(0x80000800, 2048) == self.kernel, "tick stack escaped")

    def pulse(self, *steps, resume=None):
        with self.allow(*TIMER, *NATIVE):
            SerialStartup.irq(self, TICK, *steps, interrupted=resume, stack=SCRATCH)
        self.ticks += 1
        v.require(len(self.counter_writes) == 12 and
                  self.load(CLOCK) == 10*self.ticks and not self.load(CLOCK+4) and
                  self.load(0x44a0) == self.ticks//100 and
                  self.load(0x44a4) == self.ticks % 100 * 10000000, "tick accounting")


class Worker(Clock, Sources):
    initial_depth = 0
    irq_point = None
    log_enabled = False
    dispatching = False

    def initial_steps(self):
        steps = super().initial_steps()
        cpu = self.cpu
        cpu.mem_map(TASK, 4096, RW)
        self.store(OBJECT+4, 0)  # Discard the V37 stand-in before the constructor runs.
        self.copy(0x7650, 0xfeeaa720+0x7650-0x4000, 32)
        # Extend the queue pool after DryOS has allocated the stage queue.
        v.require(not self.load(0x5d54), "stage queue not yet allocated")
        self.store(0x46bc, 4)
        cpu.mem_write(0x5d54, words(QUEUE, QUEUE+88))
        for i in range(3):
            slot = QUEUE+44*i
            cpu.mem_write(slot, words(slot-44 if i else 0, slot+44 if i < 2 else 0))
            self.store(slot+40, 0xff)
        self.code.extend([(0xfe40faf8, 0xfe40fb58), (0x2514, 0x2574), (0x24a2, 0x24a6),
                          (0xfe1419ae, 0xfe1419e6), (0xfe146130, 0xfe146136),
                          (0xfe40fd2c, 0xfe40fd74), (0xfe14b458, 0xfe14b45c),
                          (0xfe3f3c50, 0xfe3f3c5a)])
        title = self.load(0xfe743cf4)
        v.require(cpu.mem_read(title, 7) == b"RscMgr\0", "wrong task name")
        create = [(0xfe464784, (0x44, 0x388), OBJECT), (0x10ea, (24,), TASK),
                  (0x1b90, (800,), DATA), (0x203c, (title, 0x11, 0, 0x24db, TASK), 0x19a),
                  (0x10ea, (32,), MACHINE), (0xfe444cbe, (MACHINE,), 0),
                  (0x1b90, (24,), DATA+800), (0x1b90, (12,), DATA+824)]
        pos = next(i for i, step in enumerate(steps) if step[0] == 0xfe3f4270)
        steps[pos:pos] = create
        return steps

    def step(self, cpu, pc, size, data):
        if pc == 0xfe40faf8 or (pc == 0xfe3f4428 and cpu.reg_read(UC_ARM_REG_LR) == 0xfe40fb29):
            return
        if pc == 0xfe40fb58:
            # Skip resource inventory. Run both side queue constructors
            # and the same callback registration stores as in V37.
            self.store(SLOT, OBJECT)
            cpu.reg_write(UC_ARM_REG_PC, 0xfe40fd2d)
            return
        if pc == 0xfe40fd74:
            cpu.reg_write(UC_ARM_REG_R0, 0)
            cpu.reg_write(UC_ARM_REG_PC, 0xfe40fdaf)
            return
        if pc == 0x24e2 and self.dispatching and self.started:
            cpu.emu_stop()
            return
        if pc == 0x24e2 and self.dispatching:
            self.started = True
        if pc == 0xfe40f7d6:
            v.require(not self.line and cpu.reg_read(UC_ARM_REG_R0) == OBJECT and
                      cpu.reg_read(UC_ARM_REG_R1) == EVENT and
                      not cpu.reg_read(UC_ARM_REG_R2) and not cpu.reg_read(UC_ARM_REG_R3),
                      "wrong worker message")
            self.visits += 1
        if pc == 0xfe14b4f2:
            self.polls.append(cpu.reg_read(UC_ARM_REG_R0))
        if pc == 0xfe14b502:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 13, "expected an empty side queue")
        if pc == 0xfe1442d0:
            self.actions += 1
        if pc == 0xfe1428d8:
            v.require(self.line == TICK and self.load(CURRENT+4) == self.load(0x44d0) == 1
                      and not cpu.reg_read(UC_ARM_REG_CPSR) & 0x80
                      and cpu.reg_read(UC_ARM_REG_R1) == OBJECT and not self.load(0x5cb0),
                      "unexpected timer callback context")
            self.expiries.append(cpu.reg_read(UC_ARM_REG_R0))
        super().step(cpu, pc, size, data)

    def setup_worker(self):
        self.start_clock()
        self.visits = self.actions = self.posted = 0
        self.expiries, self.polls = [], []
        v.require(self.load(OBJECT+4) == TASK and self.load(OBJECT+8) == MACHINE
                  and self.load(TASK+16) == HANDLE and self.load(TASK+20) == 0xfe40f7d7
                  and self.load(QUEUE+16) == 200+(self.initial_depth << 16)
                  and self.load(QUEUE+20) == DATA
                  and self.load(MACHINE+16) == 0xfe9f0518 and self.load(MACHINE+24) == 2
                  and self.load(0x7654) == MACHINE, "worker creation")
        for i, capacity in enumerate((6, 3)):
            slot = QUEUE+44*(i+1)
            v.require(self.load(OBJECT+0xac+4*i) == HANDLE+0x20002*(i+1)
                      and self.load(slot+16) == capacity and self.load(slot+20) == DATA+800+24*i,
                      "side queue creation")

    def depth(self):
        v.require(self.load(QUEUE+16) & 0xffff == 200, "queue capacity")
        return self.load(QUEUE+16) >> 16

    def allocation(self):
        ptr = MSG+16*self.posted
        self.posted += 1
        return (0x10ea, (16,), ptr)

    def submit(self):
        with self.allow(*WORKER):
            self.call(STAGE, (TASK, OBJECT, EVENT, 0, 0), 0, self.allocation())
        v.require(self.depth() == self.posted-self.visits and
                  self.load(DATA+4*(self.posted-1)) == MSG+16*(self.posted-1),
                  "queued resource message")

    def drain(self, pause=False):
        cpu = self.cpu
        v.require(self.depth() > 0, "no worker message")
        context = cpu.context_save()
        first = not self.visits
        if first:
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, WORK_TOP)
            cpu.reg_write(UC_ARM_REG_R0, TASK)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        else:
            cpu.context_restore(self.worker)
        log = (LOG, (0x44, 2), 0)
        self.pending = deque([(0x1284, (MSG+16*self.visits,), 0), log])
        if first:
            self.pending.extend([(LOG, (0, 2), 0), (LOG, (0, 3), 0)])
        self.pending.append(log)
        self.dispatching, self.started = True, False
        self.split_pc = 0xfe1428cc if pause else None
        with self.allow(*WORKER, *TIMER, *MASK):
            cpu.emu_start(0x24db if first else 0x24e3, STOP, count=6000)
            if pause:
                v.require(cpu.reg_read(UC_ARM_REG_PC) == self.split_pc and self.load(FIELD),
                          "missed completion boundary")
                steps, self.pending = self.pending, deque()
                regs = (*range(UC_ARM_REG_R0, UC_ARM_REG_R12+1), UC_ARM_REG_LR, UC_ARM_REG_SP,
                        UC_ARM_REG_CPSR)
                saved = [cpu.reg_read(reg) for reg in regs]
                sp = cpu.reg_read(UC_ARM_REG_SP)
                frame = bytes(cpu.mem_read(sp, WORK_TOP-sp))
                self.expire(False, self.split_pc)
                v.require(saved == [cpu.reg_read(reg) for reg in regs] and
                          cpu.mem_read(sp, WORK_TOP-sp) == frame and self.load(FIELD),
                          "worker changed during expiry")
                self.pending, self.split_pc = steps, None
                cpu.emu_start(0xfe1428cd, STOP, count=4000)
        self.dispatching = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x24e2 and not self.pending and
                  self.visits == self.actions and self.depth() == self.posted-self.visits and
                  self.polls == [self.load(OBJECT+0xac), self.load(OBJECT+0xb0)]*self.visits and
                  self.load(OBJECT+8) == MACHINE and not self.load(FIELD), "worker did not return")
        self.worker = cpu.context_save()
        cpu.context_restore(context)

    def client(self):
        self.submit()
        self.drain(self.schedule == "inflight")

    def expire(self, deferred, resume=None):
        with self.ticking():
            self.tick_to_expiry(deferred, resume)

    def tick_to_expiry(self, deferred, resume):
        before, visits = self.depth(), self.visits
        deadline = self.load(CLOCK)+110
        node = self.load(ACTIVE+4)
        v.require(self.load(0x5cb0) == 1 and self.load(node+20) == deadline and
                  self.load(node+24) == 0xfe1428d9 and self.load(node+28) == OBJECT and
                  self.load(0x7678) == self.load(node+12)*2 and
                  self.load(0x7674) == int(deferred) and
                  (not deferred or self.load(0x767c) == OBJECT), "timer registration")
        for _ in range(10):
            self.pulse(resume=resume)
        v.require(self.load(CLOCK) == deadline-10 and self.load(ACTIVE) == node
                  and self.depth() == before and not self.load(0x7670), "early timer")
        with self.allow(*WORKER):
            self.pulse(*([self.allocation()] if deferred else []), resume=resume)
        v.require(self.expiries[-1] == deadline and self.load(0x7670) == 1
                  and not self.load(0x7674) and self.load(ACTIVE) == ACTIVE
                  and self.depth() == before+deferred and self.visits == visits, "timer delivery")

    def revisit(self):
        if self.schedule in ("burst", "queued"):
            for _ in range(2):
                self.submit()
                self.drain()
            if self.schedule == "queued":
                self.submit()
            self.expire(True)
            self.drain()
            if self.schedule == "queued":
                self.drain()
                self.expire(True)
                self.drain()
            self.expire(False)
        elif self.schedule == "late":
            self.expire(False)
            self.client()
            self.expire(False)
        elif self.schedule == "quiet":
            self.expire(False)
        visits, expiries = {"quiet": (1, 1), "burst": (4, 2), "queued": (6, 3),
                            "late": (2, 2), "inflight": (1, 1)}[self.schedule]
        v.require(self.visits == self.posted == visits and not self.depth() and
                  self.expiries == [110*(i+1) for i in range(expiries)]
                  and self.load(QUEUE+24) == visits*0x10001 and not self.load(0x5cb0),
                  "unexpected worker history")

    def notify_manager(self):
        self.setup_worker()
        super().notify_manager()


def check_frames(dest):
    names = {f"v38-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V38 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for pool, thumb, ten, kind, order in product(FLAGS, FLAGS, FLAGS, (0, 14), ("before", "after")):
        for name in CASES:
            class Probe(Worker):
                source_order, schedule = order, name

            r = Probe(data, packets, thumb, pool, ten, kind, "first" if order == "after" else "last")
            r.finish_start(pixels)
            runs += 1
            if dest and not thumb and ten and kind == 14 and order == "before":
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v38")
        print("PASS:", pool, thumb, ten, kind, order, "five worker schedules")
    if dest:
        check_frames(dest)
    v.require(runs == 160, "worker coverage")
    print("PASS: 160 starts, five worker schedules, one stage-one delivery per start")
    print("LIMIT: external IRQ timing, selected resource body, worker availability and storage.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
