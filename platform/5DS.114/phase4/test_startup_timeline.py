# SPDX-License-Identifier: GPL-2.0-or-later
"""V52. Put the FPGA interrupt, transaction and sequencer waits on one DryOS timer list."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R0,
                               UC_ARM_REG_R4, UC_ARM_REG_SP)

from test_services import STACK, STOP
from test_startup_clocked import DELAY, TIMER
from test_startup_device_wait import (CODE, CURRENT, FLAGS, HEAD, IDLE, INNER, LOG, OWNER, POSTER,
                                     PRIORITY, REQUEST, RUN, SEQ, SLOT, SWITCH, DeviceWait, Measured,
                                     bundle, stock, v, verify_v33, words)
from test_startup_fpga import BASE, CREATE, IRQ, PORT, WAIT

DMA, HW = IDLE+256, INNER+24
NOW, ARM, NEXT = 0x80006f84, 0x80006e04, 0x80006f3c
CASES = ("aligned", "owner-later", "poll", "poll-reply")
PATH = [(0xfe3df90c, 0xfe3df920), (0xfe3dd88e, 0xfe3dd9aa), (0xfe3ddb54, 0xfe3ddbe2),
        (IRQ-1, 0xfe3dfdd6)]


class Timeline(DeviceWait):
    def clock(self, seconds, ns):
        self.store(seconds, 0)
        self.store(ns, self.offset)
        return 0

    def sleep_poll(self):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_R0, 100)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.pending = deque([(NOW, (None, None), self.clock), (ARM, (0, DELAY), 0)])
        self.run_to(0xfe3f4500, SWITCH)
        saved, link = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == OWNER and self.load(HEAD) == POSTER+40,
                  "midpoint suspension")
        self.start_owner()
        self.call(0x80001bbf, (0, DELAY), None, (NEXT, (1, 0), 0))
        self.run_to(0x80000a97, SWITCH)
        v.require(self.load(CURRENT) == POSTER and self.load(HEAD) == OWNER+40, "midpoint wake")
        cpu.context_restore(saved)
        self.run_to(link, STOP)
        self.offset = DELAY

    def start_owner(self):
        cpu = self.cpu
        cpu.context_restore(self.owner)
        self.pending = deque([(NOW, (None, None), self.clock)])
        self.run_to(0xfe0f0969, SWITCH)
        self.resume = cpu.reg_read(UC_ARM_REG_LR)
        self.waiter = cpu.context_save()
        v.require(not self.pending and self.load(CURRENT) == IDLE and self.load(SLOT) == OWNER
                  and self.load(OWNER+52) == 1 and self.load(OWNER+56) == self.offset, "sequencer wait")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)

    def add_slot(self, ptr):
        self.store(0x46b4, (ptr-SLOT)//24+1)
        self.cpu.mem_write(0x5d3c, words(ptr, ptr))
        self.cpu.mem_write(ptr, words(0, 0, 0, 0, 0, 0xff0000))

    def start_transfer(self):
        cpu = self.cpu
        self.set_ready(DMA, 21)
        cpu.mem_write(DMA+60, bytes((128, 1)))
        cpu.mem_map(REQUEST, 4096)
        cpu.mem_map(PORT, 4096)
        cpu.mem_write(BASE+24, words(0x284, 0x286, 0x288))
        self.add_slot(INNER)
        self.pending = deque([(0xfe3ddc38, (), 0), (0xfe3f42e0, (0x288, None), self.supply),
                              (0xfe3f42e8, (0x288, None), self.capacity),
                              (0xfe3f4490, (0x286, REQUEST), 0), (0xfe3f44a8, (0x284, 4), 0),
                              (NOW, (None, None), self.clock)])
        if not self.offset:
            self.pending.append((ARM, (5, 0), 0))
        self.run_to(0xfe3e066b, SWITCH)
        self.transfer = cpu.context_save()
        self.link = cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == DMA and self.load(INNER) == POSTER
                  and self.load(POSTER+52) == 5 and self.load(POSTER+56) == self.offset,
                  "transaction wait")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        self.add_slot(HW)
        self.call(CREATE, (0, 0), None)
        token = cpu.reg_read(UC_ARM_REG_R0)
        v.require(token == (self.load(0x4640) << 17) | 6, "controller semaphore")
        self.store(BASE+4, token)
        self.copy(BASE+0xc0, 0xfeeaa720+BASE+0xa8-0x4000, 4)
        cpu.reg_write(UC_ARM_REG_R4, BASE)
        cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
        self.store(STACK-8192+20, REQUEST)
        self.pending = deque([(NOW, (None, None), self.clock)])
        if not self.offset:
            self.pending.append((ARM, (1, 0), 0))
        self.run_to(0xfe3df90d, SWITCH)
        self.handler = cpu.context_save()
        self.return_pc = cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == (IDLE if self.offset else OWNER)
                  and self.load(HW) == DMA and self.load(DMA+52) == 1 and self.load(DMA+56) == self.offset
                  and self.load(PORT+12) == 17, "hardware wait")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)

    def transaction(self):
        cpu = self.cpu
        self.owner = cpu.context_save()
        self.set_ready(IDLE, PRIORITY+1)
        self.activate_worker(RUN+8*17)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        self.offset = 0
        prior = self.profile_name.startswith("poll")
        if prior:
            self.sleep_poll()
        self.start_transfer()
        if not prior:
            self.offset = 20000000 if self.profile_name == "owner-later" else 0
            self.start_owner()
        first, second = (OWNER, DMA) if prior else (DMA, OWNER)
        v.require(self.load(HEAD) == first+40 and self.load(first+44) == second+40
                  and self.load(second+44) == POSTER+40 and self.load(HEAD+4) == POSTER+40,
                  "three timer order")
        if self.profile_name == "poll-reply":
            # Supply a clean interrupt before the first expiry. The IRQ
            # handler gives the hardware semaphore, then the task returns
            # through the descriptor callback on a separate stack.
            self.store(CURRENT+4, 1)
            self.store(PORT+16, 1)
            self.call(IRQ, (), 0)
            self.store(CURRENT+4, 0)
        else:
            next_due = {"aligned": (5, 0), "owner-later": (1, self.offset), "poll": (1, DELAY)}
            self.call(0x80001bbf, (1, 0), None, (NEXT, next_due[self.profile_name], 0))
        self.run_to(0x80000a97, SWITCH)
        selected = self.load(CURRENT)
        v.require(selected == (OWNER if self.profile_name == "poll" else DMA), "first task")
        if selected == OWNER:
            cpu.context_restore(self.waiter)
            self.pending = deque([(LOG, (0x8b, 6, None, 9), 0)])
            self.run_to(self.resume, 0xfe0f0972)
            v.require(cpu.reg_read(UC_ARM_REG_R0) == 9, "startup timeout")
            self.run_to(0xfe0f0973, 0xfe0f0988)
            v.require(self.load(0x5d3c) == SLOT and self.load(HW) == DMA and self.load(INNER) == POSTER
                      and self.load(HEAD) == DMA+40 and self.load(DMA+44) == POSTER+40
                      and self.load(SLOT+20) & 0xffffff == 0xff0000, "independent waits")
        else:
            self.finish_transfer()
        v.require(not self.pending and self.load(SEQ+32) == 0x106080 and len(self.capture) == 1
                  and self.sent == [0, 1] and not self.completions, "startup boundary")
        raise Measured

    def finish_transfer(self):
        cpu = self.cpu
        cpu.context_restore(self.handler)
        self.run_to(self.return_pc, WAIT+4)
        reply = self.profile_name == "poll-reply"
        v.require(cpu.reg_read(UC_ARM_REG_R0) == (0 if reply else 9), "transfer wait result")
        self.pending = deque([] if reply else [(0xfe46ebce, (), 0), (0xfe465410, (), 0),
                                               (0xfe465410, (), 0), (LOG, (0, 6), 0)])
        self.run_to(WAIT+5, SWITCH)
        v.require(self.load(CURRENT) == POSTER and not self.load(HW) and not self.load(INNER)
                  and not self.load(PORT+20), "callback handoff")
        cpu.context_restore(self.transfer)
        expired = self.profile_name == "aligned"
        if expired:
            self.pending.append((NEXT, (0, 0), 0))
        self.run_to(self.link, 0xfe3e0674)
        v.require(cpu.reg_read(UC_ARM_REG_R0) == 0 and self.load(0x5d3c) == INNER
                  and self.load(HEAD) == (0 if expired else OWNER+40)
                  and self.load(SLOT) == (0 if expired else OWNER), "first transaction return")

    def blocked(self):
        original = self.code
        services = (0xfe3ddc38, 0xfe3f42e0, 0xfe3f42e8, 0xfe3f4490, 0xfe3f44a8, 0xfe46ebce)
        self.code = [(a, b) for a, b in original if not any(a <= pc < b for pc in services)]
        try:
            with self.allow(*CODE, *PATH, *TIMER):
                self.transaction()
        finally:
            self.code = original


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    starts = 0
    for label in CASES:
        class Probe(Timeline):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            try:
                Probe(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                starts += 1
            else:
                raise AssertionError("missing observation")
        print("PASS:", label, "16 starts")
    v.require(starts == 64, "clock coverage")
    print("PASS: 64 observations, 16 startup deletions with both other waits pending")
    print("LIMIT: supplied clock offsets, queue delivery and task context restores. First request only.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
