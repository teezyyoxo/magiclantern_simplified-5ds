# SPDX-License-Identifier: GPL-2.0-or-later
"""V76. Carry USB accesses through the queued FpgaDMA worker and interrupt."""
from collections import deque

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK, STOP
from test_startup_fpga import CODE, INNER, POLL, PORT, Sequence, WAIT
from test_startup_usb_access_budget import (BLOCK, BUS, DELETE, DRIVER, GET, GIVE, POST,
                                            READ, SET, SPACE, STATUS, TAKE, accesses,
                                            issue, setup)
from test_usb_replay import run, v

SCAN = 0xfe3df7e4


def segment(r, entry, end, calls):
    r.pending = deque(calls)
    # A return to a previously translated block can cross the stop address.
    hook = r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, *_: cpu.emu_stop(), begin=end, end=end)
    try:
        r.cpu.emu_start(entry, end, count=4000)
    finally:
        r.cpu.hook_del(hook)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == end and not r.pending, "bus segment")


class Bus:
    def __init__(self, r):
        self.r = r
        self.cpu, self.load, self.store = r.cpu, r.load, r.store
        self.engine = None
        self.interrupts = 0
        setup(r)
        r.code.extend(CODE)
        for page in (PORT, 0xd2090000):
            if not any(lo <= page <= hi for lo, hi, _ in self.cpu.mem_regions()):
                self.cpu.mem_map(page, 4096)
        self.store(0xd209066c, 1)
        for offset, value in ((4, 0x300), (16, 0), (36, 54), (40, 55), (0xa4, 0)):
            self.store(BUS+offset, value)
        self.store(BUS+0xc0, self.load(0xfeeaa720+BUS-0x4000+0xa8))
        self.store(PORT+52, 0)

    def call(self, *args):
        Replay.call(self.r, *args)

    def service(self, handle, transaction, fault):
        cpu = self.cpu
        op, index, value, expected = transaction
        saved = cpu.context_save()
        if self.engine is None:
            cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
            entry = 0xfe3df7c7
        else:
            cpu.context_restore(self.engine)
            entry = SCAN | 1

        def supply(n):
            def write(queue, dest):
                self.store(dest, n)
                return 0
            return write

        segment(self.r, entry, WAIT, [
            (SPACE, (52, None), supply(1)), (SET, (51, 4), 0),
            (SPACE, (54, None), supply(0)), (SPACE, (55, None), supply(0)),
            (0xfe3f43d0, (51, 63, 0), 0), (0xfe52a4cc, (135,), 0),
            *((POLL, (51, mask, None), int(mask != 4)) for mask in (8, 16, 32, 4)),
            (GET, (52, None), supply(BLOCK))])
        v.require(self.load(PORT+12) == (18 if op == READ else 17)
                  and self.load(PORT+32) == (index << 24 | value << 8 | 1)
                  and self.load(PORT+36) == (0x6380 if op == READ else 0x5380), "bus registers")
        # For a missing interrupt, leave the return port untouched.
        reply = Sequence.response(self, expected, fault == "error", fault == "missing")
        segment(self.r, WAIT+1, SCAN, [
            *reply, (GIVE, (handle,), 0), (0xfe3ddc00, (), 0), (POST, (53, BLOCK), 0),
            (GET, (52, None), 1), (0xfe3f43c8, (51, 4), 0),
            *((POLL, (51, mask, None), 1) for mask in (1, 4, 2)), (0xfe52a552, (135,), 0)])
        result = self.load(self.load(BLOCK+12)) & 0xffff
        v.require(result == expected and not self.load(BUS+16) and not self.load(PORT+20),
                  "callback data and cleanup")
        self.engine = cpu.context_save()
        cpu.context_restore(saved)
        return result


def sample(r, words, misses=0, fault_at=None, fault=None):
    bus = Bus(r)
    cpu = r.cpu
    cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    plan = [t for word in words for t in accesses(word, misses)]
    entry, calls, trace = STATUS | 1, [], []
    for i, transaction in enumerate(plan):
        op, index, value, _ = transaction
        handle = 80+i
        segment(r, entry, INNER, [*calls, *issue(r, handle, op, index, value)])
        result = bus.service(handle, transaction, fault if i == fault_at else None)
        trace.append((op, index-0x81, value, result))
        segment(r, INNER+1, INNER+4, [(TAKE, (handle, 5000), 0)])
        entry, calls = INNER+5, [(DELETE, (handle,), 0)]
    segment(r, entry, STOP, calls)
    v.require(cpu.reg_read(REGS[0]) == 0 and cpu.reg_read(UC_ARM_REG_SP) == STACK-4096
              and bus.interrupts == len(plan)-int(fault == "missing")
              and r.load(DRIVER+28) == words[-1] and r.load(DRIVER) == int(words[-1] == 2),
              "status from queued transfers")
    return trace


def exercise(r):
    for words, misses, index, fault, count in (
            ((2,), 0, None, None, 12), ((1,), 2, None, None, 16),
            ((0x10001, 2), 0, None, None, 24), ((2,), 0, 7, "error", 12),
            ((0x20002, 1), 0, 8, "missing", 24), ((2,), 0, 11, "missing", 12)):
        v.require(len(sample(r, words, misses, index, fault)) == count, "transaction count")


if __name__ == "__main__":
    run("v76", exercise, [], "6400 transfers, 6272 interrupts and 128 missing interrupts")
