# SPDX-License-Identifier: GPL-2.0-or-later
"""V37. Interrupt the other 5DS.114 completion source with a serial word."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R5, UC_ARM_REG_R12, UC_ARM_REG_SP)

from test_startup_serial import (FLAGS, LOG, MASK, PNG, RW, RX, SEQ, STACK, STAGE, STOP, SerialStartup,
                                 WORD, bundle, expected_pixels, neutral, snapshot, stock, v,
                                 verify_v33, words)

OBJECT, LOGGER, RING = 0x320000, 0x321000, 0x322000
SLOT, FIELD = 0x4c4c, OBJECT+0xb8
ENTRY = 0xfe14290a
READ, MATCH, RELEASE = 0xfe0fd02e, 0xfe0fd044, 0xfe0fd05a
POINTS = {"before": None, "read": READ, "match": MATCH, "release": RELEASE, "after": None}
OTHER = [(0xfe4102cc, 0xfe4102f6), (0xfe40fad8, 0xfe40faf8), (0xfe40fdae, 0xfe40fdc0),
         (ENTRY, 0xfe142994), (0xfe141a8c, 0xfe141a94), (0xfe141d4a, 0xfe141d4e),
         (0xfe1428b6, ENTRY), (0xfe40f584, 0xfe40f5aa)]
LOGGING = [(0x27a, 0x330), (0x1d68, 0x1d6c), (0x8000733a, 0x800073c2),
           (0x80006fac, 0x80006fb0), (0x80006fb4, 0x80006fb8), (0x80007d94, 0x80007dd2)]


class Sources(SerialStartup):
    timing = "busy"
    split_pc = None
    measuring = False

    def initial_steps(self):
        steps = super().initial_steps()
        steps.remove((0xfe4102cc, (), 0))
        self.cpu.mem_map(OBJECT, 0x3000, RW)
        self.copy(SLOT, 0xfeeaa720+SLOT-0x4000, 4)
        self.copy(0x7670, 0xfeeaa720+0x7670-0x4000, 16)
        self.store(OBJECT+4, 0x19a)
        v.require(self.load(0x7670) == 1 and not self.load(0x7674), "client flags")
        v.require(not self.load(SLOT), "unexpected existing object")
        self.code.extend(OTHER)
        self.calls, self.posters, self.masks = [], [], []
        return steps

    def step(self, cpu, pc, size, data):
        if pc == self.split_pc and not self.load(0x44d0):
            cpu.emu_stop()
            return
        # Execute the wrapper and its argument forwarding. Stand in for
        # object allocation and unrelated initialization, leaving the
        # callback stores and the selected completion tail to the ROM.
        if pc == 0xfe40faf8:
            self.store(SLOT, OBJECT)
            cpu.reg_write(UC_ARM_REG_PC, 0xfe40fdaf)
            return
        if pc == 0xfe40fdc0:
            v.require(cpu.mem_read(FIELD, 8) == words(0xfe0f15bd, 0x200), "other registration")
            cpu.reg_write(UC_ARM_REG_PC, 0xfe40fad9)
            return
        if pc == 0xfe141a94:
            v.require(cpu.reg_read(UC_ARM_REG_R5) == self.load(SLOT) == OBJECT, "wrong client")
            cpu.reg_write(UC_ARM_REG_PC, 0xfe141d4b)
            return
        if pc == 0xfe141d4e:
            cpu.reg_write(UC_ARM_REG_PC, 0xfe1428b7)
            return
        if pc == 0xfe0f15bc and self.measuring:
            self.calls.append((cpu.reg_read(UC_ARM_REG_R0), self.line))
        if pc == 0xfe0fd04e and self.measuring:
            v.require(cpu.reg_read(UC_ARM_REG_CPSR) & 0x80, "unprotected mask store")
            self.masks.append((self.load(SEQ+32), cpu.reg_read(UC_ARM_REG_R0)))
        if pc == 0xfe0fd062 and self.measuring:
            self.posters.append(self.line)
        super().step(cpu, pc, size, data)

    def serial_posts(self):
        return self.source_order in ("before", "release")

    def client(self, stop=STOP, repeat=False):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(UC_ARM_REG_R0, self.load(SLOT))
        self.pending = deque([] if repeat else [(LOG, (0, 2), 0), (LOG, (0, 3), 0)])
        if self.load(0x7670):
            self.pending.appendleft((0xfe46d90c, (100, 0xfe1428d9, 0xfe1428d9, OBJECT), 0x180))
        self.split_pc = stop if stop != STOP else None
        with self.allow(*MASK):
            cpu.emu_start(ENTRY | 1, stop, count=1500)
        self.split_pc = None
        v.require(cpu.reg_read(UC_ARM_REG_PC) == stop, "other completion boundary")
        if stop == STOP:
            self.returned()

    def returned(self):
        v.require(self.cpu.reg_read(UC_ARM_REG_SP) == STACK and not self.pending
                  and self.cpu.mem_read(FIELD, 8) == words(0, 0x200), "callback was not consumed")

    def other_completion(self):
        if self.irq_point is None:
            self.client()

    def logger_steps(self):
        # An active category and two log records. Simulate the formatter,
        # copy and clock sources. Execute ring indexing, masking and stores.
        self.store(0x549c, LOGGER)
        self.cpu.mem_write(LOGGER+12, words(1, RING))
        self.cpu.mem_write(RING, words(0x4157554b, 0, 0x100, 2, 2, 0, 0))
        steps = []
        for index in range(2):
            steps.extend([(0x1d78, (None,), 0), (0x1d70, (None, 0x4c), 0),
                          (0x80006ea4, (RING+0x108+84*index, None, 0x4c), self.copy),
                          (0x80006e8c, (), 0), (0x80006e64, (RING+0x104+84*index,), 0)])
        return steps

    def irq(self, line, *services):
        if line != WORD or self.load(RX+4) or self.load(RX+8) != 4:
            return super().irq(line, *services)
        cpu, point = self.cpu, self.irq_point
        if point:
            self.client(point)
            remaining, self.pending = self.pending, deque()
            regs = (*range(UC_ARM_REG_R0, UC_ARM_REG_R12+1), UC_ARM_REG_SP, UC_ARM_REG_LR,
                    UC_ARM_REG_CPSR)
            saved = [cpu.reg_read(reg) for reg in regs]
            sp = cpu.reg_read(UC_ARM_REG_SP)
            v.require(STACK-4096 < sp < STACK, "unexpected task stack")
            frame = bytes(cpu.mem_read(sp, STACK-sp))
            v.require(self.load(SEQ+32) == (8 if point == RELEASE else 0x208) and
                      not self.posts and not self.load(0x5118), "wrong interrupt position")
        if self.log_enabled:
            services = [services[0], *self.logger_steps(), *services[1:]]
        # A translated block may already contain the return address.
        # Stop there only after exception return, never inside dispatch.
        self.split_pc = point
        with self.allow(*LOGGING):
            super().irq(line, *services, interrupted=point)
        self.split_pc = None
        if self.log_enabled:
            v.require(self.load(RING+4) == self.load(RING+24) == 2 and
                      self.load(RING+0x100) == 0 and self.load(RING+0x154) == 1,
                      "missing IRQ log records")
            self.store(0x549c, 0)
        if point:
            v.require(saved == [cpu.reg_read(reg) for reg in regs] and
                      cpu.mem_read(sp, STACK-sp) == frame and
                      self.load(SEQ+32) == (0 if point == RELEASE else 0x200)
                      and self.posts == ([1] if point == RELEASE else []), "interrupted task state")
            self.pending = remaining
            with self.allow(*MASK):
                cpu.emu_start(point | 1, STOP, count=1500)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP, "interrupted client failed to return")
            self.returned()

    def revisit(self):
        self.client(repeat=True)
        v.require(self.load(0x7674) == 1 and self.load(0x767c) == OBJECT, "missing deferred visit")
        self.call(0xfe1428d9, (OBJECT,), None, (STAGE, (0x19a, OBJECT, 0x1d, 0, 0), 0))
        v.require(self.load(0x7670) == 1 and not self.load(0x7674), "timer callback")
        self.client(repeat=True)

    def notify_manager(self):
        self.measuring = True
        super().notify_manager()
        self.revisit()
        expected = [(0x200, None), (8, WORD)]
        if self.source_order == "after":
            expected.reverse()
        left = 8 if self.serial_posts() else 0x200
        v.require(self.masks == [(0x208, left), (left, 0)] and self.calls == expected
                  and self.posters == [WORD if self.serial_posts() else None]
                  and self.posts == [1] and not self.load(SEQ+32), "wrong source or duplicate")
        self.measuring = False


def check_frames(dest):
    names = {f"v37-{heap}-{case}.png" for heap in ("nested", "fallback") for case in POINTS}
    v.require({p.name for p in dest.iterdir()} == names, "V37 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    task = irq = 0
    for pool, thumb, ten, kind, logging in product(FLAGS, FLAGS, FLAGS, (0, 14), FLAGS):
        for name, boundary in POINTS.items():
            class Probe(Sources):
                source_order, irq_point, log_enabled = name, boundary, logging

            order = "first" if name == "after" else "last"
            r = Probe(data, packets, thumb, pool, ten, kind, order)
            r.finish_start(pixels)
            irq += r.serial_posts()
            task += not r.serial_posts()
            if dest and not thumb and ten and kind == 14 and logging:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v37")
        print("PASS:", pool, thumb, ten, kind, logging, "five source orders")
    if dest:
        check_frames(dest)
    v.require((task, irq) == (96, 64), "source coverage")
    print("PASS: 160 single deliveries, 96 task posts, 64 IRQ posts, 80 active logger controls")
    print("LIMIT: selected client tail, supplied services, interrupt timing and logger state.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
