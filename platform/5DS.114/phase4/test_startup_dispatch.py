# SPDX-License-Identifier: GPL-2.0-or-later
"""V47. Separate CPU interrupt masking from a DryOS dispatch hold."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_traffic import (CURRENT, FILE, FLAGS, FQUEUE, OWNER, PM_ENTRY, PQUEUE, PROP,
                                  SEQ, STAGE, TOP, Defaults, Measured, Traffic, bundle,
                                  expected_pixels, stock, v, verify_v33)

HOLD, RELEASE = 0xfe3f4348, 0xfe3f4350
MASK, RESTORE = 0xfe3f4440, 0xfe3f4448
PRIMITIVES = [(HOLD, HOLD+4), (RELEASE, RELEASE+4), (0x1dc8, 0x1dee), (0x1fc4, 0x1ffc),
              (MASK, MASK+4), (RESTORE, RESTORE+4), (0x186e, 0x1876), (0x1ada, 0x1aee),
              (0xfe333994, 0xfe3339b8)]


class Dispatch(Traffic):
    checking_masks = False

    def startup_sequence(self, gui):
        self.checking_masks = True
        self.irq, self.gates, self.sends, self.holds = [], [], [], []
        with self.allow(*PRIMITIVES):
            super().startup_sequence(gui)
        self.checking_masks = False

    def check_caller(self):
        # Replay the earlier startup block separately with a single
        # runnable task. Bound the configuration and timer services.
        cpu = self.cpu
        saved = cpu.context_save()
        self.pending = deque([(0x2028, (), 0), (0xfe59567c, (0x386d4380,), 0),
                              (0xfe3f3f30, (0xfe59567d, None, 0x386d4380), 0)])
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        with self.allow((0xfe0ef76e, 0xfe0ef78a), (0xfe3f3f10, 0xfe3f3f14), (0x1dee, 0x1e02)):
            cpu.emu_start(0xfe0ef76f, 0xfe0ef78a, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0ef78a and not self.pending
                  and self.holds == [(0x80000f02, OWNER, 0), (0x80000f1e, OWNER, 1)]
                  and not self.load(0xbcd0) and not self.load(OWNER+72) >> 24, "early dispatch release")
        cpu.context_restore(saved)
        super().check_caller()

    def step(self, cpu, pc, size, data):
        if self.checking_masks:
            if pc in (MASK, RESTORE, 0x186e, 0x1872) and self.pending and self.pending[0][0] == pc:
                # Retain the inherited service order. Replace its token with
                # the real CPSR mask returned by the two copied-code veneers.
                self.pending.popleft()
            if pc == 0xfe333994:
                self.irq.append(cpu.reg_read(UC_ARM_REG_CPSR) & 128)
            if pc == 0xfe3339a6:
                v.require(self.irq and self.irq.pop() == cpu.reg_read(REGS[0])
                          and cpu.reg_read(UC_ARM_REG_CPSR) & 128, "interrupt mask restore")
            if pc in (0x80000f02, 0x80000f1e):
                self.holds.append((pc, self.load(CURRENT), self.load(OWNER+72) >> 24))
            if pc == STAGE and not self.native and self.early and self.received == [0, 1]:
                self.sends.append((self.load(CURRENT), self.load(CURRENT+4), self.load(OWNER+72) >> 24,
                                   self.load(0xbcd0), cpu.reg_read(UC_ARM_REG_CPSR) & 128))
            if self.native and pc == 0x800054da and self.load(CURRENT) == OWNER:
                self.gates.append((self.load(CURRENT+4), self.load(OWNER+72) >> 24, cpu.reg_read(REGS[3])))
        super().step(cpu, pc, size, data)

    def buffer_registrations(self, count, calls):
        # Positive control only. Bracket the V46 send group with real
        # DryOS calls. The outer release can switch away before returning.
        cpu = self.cpu
        if count == 5:
            for depth in (1, 2):
                Defaults.call(self, HOLD, (), 0)
                v.require(self.load(OWNER+72) >> 24 == self.load(0xbcd0) == depth, "dispatch hold")
            for i, msg in enumerate(self.capture[1:4]):
                Defaults.call(self, STAGE, (PROP, *msg[1:]), 0)
                v.require(self.load(PQUEUE+16) == 512+(i << 16), "deferred property queue")
            Defaults.call(self, RELEASE, (), 0)
            v.require(self.load(CURRENT) == OWNER and len(self.entries) == 5
                      and self.load(OWNER+72) >> 24 == self.load(0xbcd0) == 1, "inner release")
            for msg in self.capture[4:4+self.cut]:
                Defaults.call(self, STAGE, (FILE, *msg[1:]), 0)
            v.require(self.load(FQUEUE+16) == 2000+(self.cut << 16), "file backlog")
            cpu.reg_write(UC_ARM_REG_SP, TOP-0x7800)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            start = RELEASE
        else:
            cpu.context_restore(self.delayed)
            start = 0x24e3
        self.pending = deque(calls)
        self.before = count
        self.pausing = count < 7
        cpu.emu_start(start, STOP, count=60000)
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == (0x24e2 if self.pausing else STOP)
                  and self.load(PQUEUE+16) == 512+((7-count) << 16) and not self.load(0xbcd0)
                  and not self.load(OWNER+72) >> 24, "dispatch release")
        self.delayed = cpu.context_save()
        self.pausing = False

    def call(self, name, args, expected, *calls, **opts):
        masked = self.scenario == "masked" and self.early and name == PM_ENTRY and len(self.entries) == 5
        if masked:
            Defaults.call(self, MASK, (), 0)
        super().call(name, args, expected, *calls, **opts)
        if masked:
            v.require(self.load(CURRENT) == OWNER and len(self.entries) == 6
                      and self.cpu.reg_read(UC_ARM_REG_CPSR) & 128, "masked handoff")
            Defaults.call(self, RESTORE, (0,), None)

    def transport(self):
        ordinary = [(0x80000f02, OWNER, 0), (0x80000f1e, OWNER, 1)]
        v.require(self.sends == [(OWNER, 0, 0, 0, 0)]*6 and self.holds == ordinary and not self.irq,
                  "stage-one sender state")
        super().transport()
        extra = [(0x80000f02, OWNER, 0), (0x80000f02, OWNER, 1),
                 (0x80000f1e, OWNER, 2), (0x80000f1e, OWNER, 1)]
        control = self.cut is not None
        gates = [(0, 0, 1)]*5+[(0, 2, 0)] if control else [(0, 0, 1)]*8
        v.require(not self.irq and self.holds == ordinary+(extra if control else [])
                  and self.gates == gates and not self.load(CURRENT+4), "handoff decision")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name in ("normal", "masked", "before", "between", "after"):
        class Probe(Dispatch):
            scenario = name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(name == "after" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(name != "after", "unexpected completion")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, "16 starts, 6 captured sends and 32 worker entries each")
    v.require((complete, held) == (64, 16), "traffic coverage")
    print("PASS: 80 starts, 64 verified menus and 16 pending 0x80")
    print("LIMIT: reconstructed task pool, captured sends, supplied traffic and explicit dispatch controls.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
