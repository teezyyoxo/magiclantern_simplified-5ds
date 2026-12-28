# SPDX-License-Identifier: GPL-2.0-or-later
"""V48. Separate the pre-constructor semaphore from the registration sends."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R5, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_defaults import FM, FM_TASK, KEY, LOG, SYNC, VALUE
from test_startup_dispatch import (CURRENT, FILE, FLAGS, FQUEUE, OWNER, PM_ENTRY, PROP, SEQ, TOP, STAGE,
                                   Dispatch, Measured, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_queue import POSTER, PRIORITY, RECV, SWITCH, words
from test_startup_request import SYNC as SEMAPHORE
from test_startup_traffic import MANAGER, START

SLOT, HANDLE = POSTER+128, 0x454c
TAKE, DELETE = 0xfe3f44e0, 0xfe3f44d8
WAIT = [*SEMAPHORE, *START, (0xfe0efff4, 0xfe0f0010), (0xfe0ee852, 0xfe0ee868),
        (0xfe3f43f8, 0xfe3f43fc), (0xfe3f4480, 0xfe3f4484), (0x22d2, 0x22ec),
        (TAKE, TAKE+4), (DELETE, DELETE+4), (0x1944, 0x1986), (0x1ce8, 0x1cec),
        (0x80002044, 0x8000208a), (0x80004e6c, 0x80004ea8), (0x80001bbe, 0x80001c10),
        (0x8000197a, 0x800019a2), (0x80004f44, 0x80004f52)]
RETRY = [(0xfe3f43a8, 0xfe3f43ac), (0x2574, 0x25c6), (0x3122, 0x31a0),
         (0x800054fc, 0x80005552), (0x80005552, 0x800055e6)]


class Pressure(Exception):
    """End the supplied full-queue case at the retry return."""


class Registration(Dispatch):
    scenario = "ready"
    pause = None
    count_at_delete = 0

    def step(self, cpu, pc, size, data):
        if pc == self.pause:
            cpu.emu_stop()
            return
        if self.native and self.early:
            if pc == 0x259a:
                self.retry = cpu.reg_read(UC_ARM_REG_R0)
            if pc == 0xfe5a7d28:
                self.key = cpu.reg_read(UC_ARM_REG_R0)
            if pc == 0xfe46ebce and self.pending[0][0] == pc:
                v.require(self.key == SYNC and self.pending.popleft()[1] == (FM+0x70, VALUE), "string copy")
                return
            if pc == 0xfe5a7d9c and self.key == KEY:
                self.depth = self.load(FQUEUE+16) >> 16
                v.require(self.depth == (19 if self.scenario == "after" else 17)
                          and self.load(CURRENT) == MANAGER, "count position")
                if self.scenario == "full":
                    ring = self.load(FQUEUE+20)
                    # Supply earlier occupancy. Keep the first 17 genuine posts
                    # intact and place the next write cursor at the front.
                    cpu.mem_write(ring+4*self.depth, words(*([0x330500]*(2000-self.depth))))
                    self.store(FQUEUE+16, 2000 | (2000 << 16))
                    self.store(FQUEUE+24, 0)
        super().step(cpu, pc, size, data)

    def run_to(self, start, end):
        self.pause = end
        self.cpu.emu_start(start, STOP, count=60000)
        self.pause = None
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == end, f"did not reach {end:#x}")

    def initial_messages(self):
        super().initial_messages()
        self.code.append((0xfe46ebce, 0xfe46ebde))
        cpu = self.cpu
        saved = cpu.context_save()
        # One free semaphore slot and a task-owned timeout node. Replay
        # this stage-zero fragment separately before stage one begins.
        self.store(0x46b4, 1)
        cpu.mem_write(0x5d38, words(SLOT, SLOT, SLOT))
        cpu.mem_write(SLOT, words(0, 0, 0, 0, 0, 0xff0000))
        cpu.mem_write(OWNER+60, bytes((128, 1)))
        self.pending = deque([(0xfe3f4360, (None, 17, 1024, 0xfe0ee853, 0), 0x188)])
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_R5, 0x451c)
        with self.allow(*WAIT):
            self.run_to(0xfe0efff5, 0xfe0f0010)
            self.handle = self.load(HANDLE)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0f0010 and not self.pending
                      and not self.load(SLOT+8) and self.load(SLOT+12) == 1
                      and self.handle == (self.load(0x4640) << 17) | 2, "startup semaphore")
            if self.scenario not in ("wake", "timeout"):
                self.produce()
                v.require(self.load(SLOT+8) == 1, "missing initial token")
        cpu.context_restore(saved)

    def produce(self):
        # The task launch and the device service result are supplied.
        self.call(0xfe0ee853, (0,), 0, (0xfe3e0314, (), 0), (0xfe3f4140, (), 0))

    def file_setup(self):
        steps = super().file_setup()
        pos = next(i for i, step in enumerate(steps) if step[0] == TAKE)
        v.require(steps[pos+1][0] == DELETE, "setup order")
        steps[pos:pos+2] = []
        return steps

    def run_stage(self, start):
        if self.received != [0]:
            return super().run_stage(start)
        cpu = self.cpu
        with self.allow(*WAIT):
            self.run_to(start, 0xfe0f0968)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0f0968 and len(self.capture) == 1
                      and self.load(CURRENT) == OWNER, "wait placement")
            v.require(self.load(HANDLE) == self.handle, "pre-constructor handle")
            tail = self.pending
            self.pending = deque()
            if self.scenario in ("wake", "timeout"):
                self.blocked()
            else:
                self.run_to(0xfe0f0969, 0xfe0f0972)
                v.require(not cpu.reg_read(UC_ARM_REG_R0), "initial take")
                self.run_to(0xfe0f0973, 0xfe0f0988)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0f0988 and not self.pending
                      and self.load(SLOT+8) == self.count_at_delete and self.load(0x5d3c) == SLOT
                      and not self.load(0x468c) and self.load(CURRENT) == OWNER and len(self.capture) == 1, "semaphore deletion")
            self.pending = tail
        super().run_stage(0xfe0f0989)

    def blocked(self):
        cpu = self.cpu
        idle = self.set_ready(POSTER, PRIORITY+1)

        def clock(seconds, ns):
            self.store(seconds, 0)
            self.store(ns, 0)
            return 0

        self.pending = deque([(0x80006f84, (None, None), clock), (0x80006e04, (1, 0), 0)])
        self.run_to(0xfe0f0969, SWITCH)
        resume = cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == POSTER and self.load(SLOT) == OWNER
                  and self.load(SLOT+8) == 0xffffffff and self.load(0x468c) == OWNER+40
                  and self.load(OWNER+52) == 1 and not self.load(OWNER+56) and not self.load(self.row)
                  and len(self.capture) == 1, "semaphore wait")
        # Supply context changes at the native switch boundary. The
        # timer or give path has to put the waiter back on its ready row.
        saved = cpu.context_save()
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        timeout = self.scenario == "timeout"
        if timeout:
            self.call(0x80001bbf, (1, 0), None)
            self.pending = deque([(LOG, (0x8b, 6, None, 9), 0)])
        else:
            cpu.mem_write(idle, bytes(8))
            idle = self.set_ready(POSTER, 17)
            self.store(CURRENT+12, idle)
            self.produce()
            self.pending = deque([(0x80006f3c, (0, 0), 0)])
        v.require(not self.load(SLOT) and not self.load(SLOT+8) and self.load(self.row) == OWNER
                  and self.load(OWNER+72) & 255 == (254 if timeout else 0), "wake result")
        cpu.mem_write(idle, bytes(8))
        self.store(CURRENT, OWNER)
        self.store(CURRENT+12, self.row)
        cpu.context_restore(saved)
        self.run_to(resume, 0xfe0f0972)
        v.require(cpu.reg_read(UC_ARM_REG_R0) == (9 if timeout else 0), "timed return")
        self.run_to(0xfe0f0973, 0xfe0f0988)

    def call(self, name, args, expected, *calls, **opts):
        if self.scenario == "full" and name == PM_ENTRY and self.early and len(self.entries) == 5:
            # Same worker launch as V46, with a stop inside the count callback.
            original = self.code
            self.code = [r for r in original if not r[0] <= 0x10ea < r[1]]
            try:
                self.launch(self.fm_args, FILE, PROP+0x2000, TOP-0x6000)
            finally:
                self.code = original
            self.native = True
            self.result = expected
            with self.allow(*START, *RETRY):
                self.pressure(args, calls)
            raise Pressure
        super().call(name, args, expected, *calls, **opts)

    def enter(self, args):
        for reg, val in zip(REGS, args):
            self.cpu.reg_write(reg, val)
        self.cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.cpu.reg_write(UC_ARM_REG_LR, STOP | 1)

    def pressure(self, args, calls):
        cpu = self.cpu
        self.pending = deque(calls)
        self.enter((PROP, *args[:3]))
        self.store(STACK, args[3])
        self.run_to(STAGE, 0x80005506)
        v.require(self.key == KEY and self.load(CURRENT) == MANAGER and
                  cpu.reg_read(REGS[3]) == 0x8000cb1c and not self.load(0x8000cb1c)
                  and not self.load(0x8000cb20), "nonblocking timeout")
        first = self.message
        self.pending = deque([(0x1284, (first,), 0), (LOG, (0x24, 6, None, 13), 0)])
        self.run_to(0x80005507, 0xfe3f43a8)
        sp = cpu.reg_read(UC_ARM_REG_SP)
        v.require(not self.pending and tuple(cpu.reg_read(r) for r in REGS) == (FM_TASK, FM, 1, KEY)
                  and self.load(sp) == VALUE and not self.load(sp+4), "count retry")
        cpu.reg_write(UC_ARM_REG_R0, FILE)
        self.run_to(0xfe3f43a8, SWITCH)
        resume = cpu.reg_read(UC_ARM_REG_LR)
        retry = self.load(self.load(MANAGER+24))
        v.require(retry == self.retry and retry != first and not self.pending
                  and self.load(CURRENT) == OWNER and self.load(FQUEUE) == MANAGER
                  and self.load(FQUEUE+12) == 1 << 16
                  and cpu.mem_read(retry, 16) == words(FM, 1, KEY, VALUE)
                  and resume == 0x8000553b, "blocked retry")
        # Supply a single read from the newly selected task. Let the kernel
        # move the blocked sender's packet into the freed slot and wake it.
        sender = cpu.context_save()
        ring = self.load(FQUEUE+20)
        head = self.load(ring)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        self.enter((self.load(FILE+16), SLOT+64, 0))
        # Enter the Thumb target of the receive veneer directly.
        self.run_to(self.load(RECV+4), SWITCH)
        v.require(self.load(SLOT+64) == head and self.load(CURRENT) == MANAGER
                  and not self.load(FQUEUE+12) and self.load(ring) == retry
                  and self.load(FQUEUE+16) == 2000 | (2000 << 16)
                  and self.load(FQUEUE+24) == 0x10001, "retry wake")
        cpu.context_restore(sender)
        self.run_to(resume, 0xfe5a7dc2)
        v.require(not cpu.reg_read(UC_ARM_REG_R0) and self.load(SEQ+32) == 0x102080
                  and not self.completions, "retry return")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = pressure = 0
    for name in ("ready", "wake", "timeout", "after", "full"):
        class Probe(Registration):
            scenario = name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Pressure:
                v.require(name == "full", "unexpected retry")
                pressure += 1
            except Measured:
                v.require(name == "after" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(name in ("ready", "wake", "timeout"), "unexpected completion")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, "16 starts, file queue depth before count", r.depth)
    v.require((complete, held, pressure) == (48, 16, 16), "registration coverage")
    print("PASS: 80 starts, 48 verified menus, 16 pending 0x80 and 16 stopped after retry")
    print("LIMIT: supplied clock, producer schedule, task switches at waits, device services and pressure.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
