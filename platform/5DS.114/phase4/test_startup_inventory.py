# SPDX-License-Identifier: GPL-2.0-or-later
"""V41. Exercise two inactive 5DS.114 notification paths as isolated controls."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R6, UC_ARM_REG_R8,
                               UC_ARM_REG_R9, UC_ARM_REG_SP)

from test_startup_request import (ALLOC, CURRENT, DEBUG, DRIVER, ENVELOPE, FLAGS, HOLD, INFO,
                                  INBOX, JOB, KEY, LOG, OWNER, STOP, THREAD, UNLOCK, WAIT,
                                  Request, bundle, expected_pixels, stock, v, verify_v33, words)
from test_startup_resource import FIELD, OBJECT, SLOT

SLOTS, META, ORDER, STACK = 0x328600, 0x328640, 0x328680, 0x329800
CACHE, EXTRA, RETURN = 0x7690, 0xbb68, 0xfe0efdf0
FREE = 0xffffffff
COUNT = [(0xfe4473c8, 0xfe44748a), (0xfe447660, 0xfe44767e)]
BUILD = [(0xfe40fcdc, 0xfe40fd2c), (0xfe43fbac, 0xfe43fd76)]
HELPERS = [(0xfe144e60, 0xfe144ed6), (0xfe141e5e, 0xfe141e76),
           (0xfe19e688, 0xfe19e6f4), (0xfe441ff8, 0xfe442072), (0xfe4442a2, 0xfe4442e8),
           (0xfe1416cc, 0xfe1418d4), (0xfe19e6f4, 0xfe19e702), (0xfe152756, 0xfe152768),
           (0x80003572, 0x80003598), (0x80003c3a, 0x80003cb2), (0x80007e92, 0x80007ef0),
           (0x80006956, 0x8000695c)]
BUSY = (LOG, (0x44, 3), 0)
SUM_LOG = (LOG, (0x80, 1), 0)


def inventory(r):
    """Run the last constructor loop with the earlier loops' register inputs."""
    cpu = r.cpu
    frame, steps = cpu.context_save(), r.pending
    r.pending = deque([(0xfe464784, (0x44, 48), SLOTS)])
    cpu.reg_write(UC_ARM_REG_R6, SLOT)
    cpu.reg_write(UC_ARM_REG_R8, FREE)
    cpu.reg_write(UC_ARM_REG_R9, 4)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.split_pc = 0xfe40fd2c
    with r.allow(*BUILD, *COUNT):
        cpu.emu_start(0xfe40fcdd, STOP, count=1500)
    r.split_pc = None
    v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe40fd2c and not r.pending
              and r.load(OBJECT+0x384) == SLOTS and all(
                  cpu.mem_read(SLOTS+8*i, 8) == words(0x425cec00+i*0xc0000, FREE)
                  for i in range(6)), "six resource slots")
    r.copy(CACHE, 0xfeeaa720+CACHE-0x4000, 4)
    v.require(not r.load(CACHE), "initial count cache")
    r.store(OBJECT+0x88, META)
    r.store(META+16, 2)
    r.store(EXTRA, 1)
    cpu.context_restore(frame)
    r.pending = steps


class Sampled(Exception):
    """Stop the sender fixture before it registers any incoming resource key."""


class Publisher(Request):
    schedule = "isolated"
    source_order = "before"

    def step(self, cpu, pc, size, data):
        if pc == 0xfe3f4278:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == KEY and cpu.reg_read(UC_ARM_REG_R2) == 4
                      and cpu.reg_read(UC_ARM_REG_LR) == 0xfe19e6f1, "resource RPC")
            self.values.append(self.load(cpu.reg_read(UC_ARM_REG_R1)))
            return
        if pc == 0xfe19e6f0:
            self.status.append(cpu.reg_read(UC_ARM_REG_R0))
        super().step(cpu, pc, size, data)

    def update(self, count, *, decline=False, alternate=False):
        cpu = self.cpu
        start, stop = (0xfe141e5f, 0xfe141e76) if alternate else (0xfe144e61, STOP)
        self.pending = deque([] if alternate else [SUM_LOG])
        before = self.load(CACHE)
        attempt = alternate or before != count
        send = attempt and not decline
        value = count | ((self.load(META+16)+self.load(EXTRA)) << 4)
        n, sent = len(self.values), len(self.transmit)
        if attempt:
            self.pending.extend([DEBUG, (ALLOC, (27,), 0 if decline else JOB)])
        if send:
            self.store(JOB-4, JOB-32)
            self.pending.extend([(0x8000ac54, (JOB+20, None, 4), self.copy),
                                 (0x10ea, (16,), ENVELOPE), (0x1284, (ENVELOPE,), 0),
                                 INFO, DRIVER, HOLD, (0x8000700c, (0x64, 30000), 0), DRIVER,
                                 *[DRIVER]*4, *UNLOCK, (0x1284, (JOB-32,), 0)])
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.reg_write(UC_ARM_REG_R0, OBJECT)
        if alternate:
            self.store(STACK+16, count)
            self.store(STACK+36, self.load(META+16)+self.load(EXTRA))
        if send:
            # Keep the stop hook active across the interrupt return when
            # Unicorn reuses a previously translated block.
            self.split_pc = WAIT
            cpu.emu_start(start, STOP, count=5000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and self.load(CURRENT) == THREAD
                      and self.load(CACHE) == before, "control send boundary")
            self.complete(WAIT)
            start = WAIT | 1
        self.split_pc = stop if alternate else None
        cpu.emu_start(start, STOP, count=2500)
        self.split_pc = None
        packet = tuple(self.transmit[sent:])
        v.require(cpu.reg_read(UC_ARM_REG_PC) == stop and cpu.reg_read(UC_ARM_REG_SP) == STACK
                  and not self.pending and self.load(CURRENT) == OWNER and self.load(INBOX) == THREAD
                  and self.values[n:] == [value]*attempt and self.status[n:] == [5 if decline else 0]*attempt
                  and self.load(CACHE) == (before if alternate else count)
                  and packet == (0x2000000 | KEY, 0x4000004, 0x8000000 | value, 0x8000000)*send,
                  "notification payload, suppression or return")
        return packet

    def checkout(self, index):
        address = self.load(SLOTS+8*index)
        self.cpu.mem_write(ORDER+28, words(RETURN | 1, ORDER+64))
        self.call(0xfe441ff9, (OBJECT, ORDER), self.load(0xbb2c),
                  *([BUSY, BUSY] if index == 5 else []),
                  (RETURN, (ORDER+64, address, 0xc0000), 0), (0xfe3f4520, (ORDER,), 0))
        v.require(not self.load(SLOTS+8*index+4), "slot checkout")

    def release(self, index):
        self.store(ORDER+16, self.load(SLOTS+8*index))
        self.call(0xfe4442a3, (OBJECT, ORDER), self.load(0xbb2c),
                  *([BUSY] if index == 5 else []), (0xfe3f4520, (ORDER,), 0))
        v.require(self.load(SLOTS+8*index+4) == FREE, "slot release")

    def run_request(self):
        # This is a separate emulator instance. Neither sender is on the
        # active startup route. Call them directly without changing ROM bytes.
        inventory(self)
        self.pending, self.stop_at = deque(), None
        self.values, self.status = [], []
        self.store(FIELD, 0)
        with self.allow(*COUNT, *HELPERS):
            first = self.update(6)
            self.update(6)
            self.store(EXTRA, 2)  # Only the upper field changes.
            self.update(6)
            self.checkout(0)
            changed = self.update(5)
            self.release(0)
            self.update(6)
            self.checkout(0)
            self.update(5, decline=True)  # Save the count even on allocation failure.
            self.update(5)
            self.release(0)
            self.update(6)
            for i in range(6):
                self.checkout(i)
                self.update(5-i)
                self.update(5-i)
            v.require(self.load(0xbb88) == 1 and self.load(self.load(OBJECT+12)) == 0xd0002,
                      "pool exhausted")
            for i in reversed(range(6)):
                self.release(i)
                self.update(6-i)
            v.require(not self.load(0xbb88) and self.load(self.load(OBJECT+12)) == 0xc0003,
                      "resource return")
            # The other packing site consumes two precomputed stack fields.
            other = self.update(3, alternate=True)
            repeated = self.update(3, alternate=True)
        v.require(other == repeated and first and changed and len(self.values) == 19
                  and self.status == [0]*3+[5]+[0]*15 and self.transport == [0]*18
                  and len(self.transmit) == self.polls_seen == 72, "isolated sources")
        raise Sampled((first, changed, other, repeated))


def sample(data, packets, pixels, pool=True, thumb=False, ten=True, kind=14):
    try:
        Publisher(data, packets, thumb, pool, ten, kind, "last").finish_start(pixels)
    except Sampled as done:
        return done.args[0]
    raise AssertionError("sender fixture entered primary startup")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        frames = sample(data, packets, pixels, pool, thumb, ten, kind)
        v.require([p[2] & 0xffff for p in frames] == [0x36, 0x45, 0x43, 0x43], "sample values")
        runs += 1
        print("PASS:", pool, thumb, ten, kind, "six slot transitions in both directions")
    v.require(runs == 16, "isolated sender coverage")
    print("PASS: 16 isolated fixtures, 304 send attempts, 288 messages, 16 allocation declines")
    print("LIMIT: direct calls to inactive primary code. No secondary firmware executed.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
