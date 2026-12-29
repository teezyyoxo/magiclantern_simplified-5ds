# SPDX-License-Identifier: GPL-2.0-or-later
"""V51. Compare one device transaction with the outer sequencer wait."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_services import STACK
from test_startup_clocked import (CURRENT, FLAGS, HEAD, IDLE, LOG, OWNER, POSTER, PRIORITY, RUN, SLOT,
                                 SWITCH, Clocked, bundle, stock, v, verify_v33)
from test_startup_queue import SEQ, words

INNER = SLOT+24
REQUEST = 0x350000
CODE = [(0xfe3e066a, 0xfe3e0674), (0xfe3de1d8, 0xfe3de2a8), (0xfe3dd5d4, 0xfe3dd5dc),
        (0xfe3f4124, 0xfe3f412e)]


class Measured(Exception):
    """End this timing test at cleanup or after the late transfer returns."""


class DeviceWait(Clocked):
    when = "outstanding"

    @property
    def count_at_delete(self):
        return int(self.when == "together")

    def supply(self, pool, destination):
        self.store(destination, REQUEST)
        return 0

    def capacity(self, pool, destination):
        self.store(destination, 1)
        return 0

    def complete(self, transfer, link, late):
        # Supply the completion at an interrupt boundary and dispatch
        # the highest ready task. Finish the first transfer only.
        cpu = self.cpu
        self.store(CURRENT+4, 1)
        self.call(self.load(REQUEST+8), (0xb0b, self.load(REQUEST+12)), 0)
        self.store(CURRENT+4, 0)
        self.run_to(0x80000a97, SWITCH)
        v.require(self.load(CURRENT) == POSTER, "transaction resumed")
        cpu.context_restore(transfer)
        self.pending = deque([(0x80006f3c, (0, 0), 0)] if late else [])
        self.run_to(link, 0xfe3e0674)
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_R0) == 0xb0b
                  and self.load(0x5d3c) == (SLOT if self.when == "after" else INNER), "transaction result")

    def blocked(self):
        original = self.code
        services = (0xfe3ddc38, 0xfe3f42e0, 0xfe3f42e8, 0xfe3f4490, 0xfe3f44a8)
        self.code = [(a, b) for a, b in original if not any(a <= pc < b for pc in services)]
        try:
            with self.allow(*CODE):
                self.transaction()
        finally:
            self.code = original

    def transaction(self):
        cpu = self.cpu
        saved = cpu.context_save()
        idle = self.set_ready(IDLE, PRIORITY+1)
        worker = RUN+8*17
        self.activate_worker(worker)
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        # Extend the fixture's semaphore pool with exactly one free slot.
        cpu.mem_map(REQUEST, 4096)
        self.store(0x46b4, 2)
        cpu.mem_write(0x5d3c, words(INNER, INNER))
        cpu.mem_write(INNER, words(0, 0, 0, 0, 0, 0xff0000))
        cpu.mem_write(0x5b3c, words(0x284, 0x286, 0x288))
        self.pending = deque([(0xfe3ddc38, (), 0), (0xfe3f42e0, (0x288, None), self.supply),
                              (0xfe3f42e8, (0x288, None), self.capacity),
                              (0xfe3f4490, (0x286, REQUEST), 0), (0xfe3f44a8, (0x284, 4), 0),
                              (0x80006f84, (None, None), self.clock), (0x80006e04, (5, 0), 0)])
        self.run_to(0xfe3e066b, SWITCH)
        transfer, link = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        callback, arg = self.load(REQUEST+8), self.load(REQUEST+12)
        v.require(not self.pending and self.load(CURRENT) == OWNER and self.load(INNER) == POSTER
                  and self.load(HEAD) == POSTER+40 and self.load(POSTER+52) == 5
                  and not self.load(POSTER+56) and self.load(REQUEST) == 0xfe74be1c
                  and self.load(REQUEST+4) == 0x110000 and callback == 0xfe3dd5d5
                  and (self.load(arg+4) & 0x1ffff) == 4, "transaction wait")

        cpu.context_restore(saved)
        self.pending = deque([(0x80006f84, (None, None), self.clock), (0x80006e04, (1, 0), 0)])
        self.run_to(0xfe0f0969, SWITCH)
        waiter, resume = cpu.context_save(), cpu.reg_read(UC_ARM_REG_LR)
        v.require(not self.pending and self.load(CURRENT) == IDLE and self.load(SLOT) == OWNER
                  and self.load(HEAD) == OWNER+40 and self.load(OWNER+44) == POSTER+40
                  and self.load(OWNER+52) == 1 and self.load(HEAD+4) == POSTER+40,
                  "deadline order")
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        late = self.when != "early"
        # Both waits were armed at the same supplied origin. Service
        # the timer immediately before or exactly at the earlier deadline.
        if late:
            self.call(0x80001bbf, (1, 0), None, (0x80006f3c, (5, 0), 0))
        else:
            self.call(0x80001bbf, (0, 999999999), None, (0x80006f3c, (1, 0), 0))

        if self.when in ("early", "together"):
            self.complete(transfer, link, late)
            # Model the remaining work as immediate in the two controls.
            self.call(0xfe0ee853, (0,), 0, (0xfe3e0314, (), 0), (0xfe3f4140, (), 0))
            cpu.mem_write(worker, bytes(8))

        self.run_to(0x80000a97, SWITCH)
        v.require(self.load(CURRENT) == OWNER and self.load(CURRENT+12) == self.row, "resume order")
        cpu.mem_write(idle, bytes(8))
        cpu.context_restore(waiter)
        self.pending = deque([(LOG, (0x8b, 6, None, 9), 0)] if late else [(0x80006f3c, (0, 0), 0)])
        self.run_to(resume, 0xfe0f0972)
        v.require(cpu.reg_read(UC_ARM_REG_R0) == (9 if late else 0), "outer wait")
        self.run_to(0xfe0f0973, 0xfe0f0988)
        v.require(not self.pending and self.load(0x5d40) == SLOT and self.load(SLOT+8) == self.count_at_delete
                  and self.load(SLOT+20) & 0xffffff == 0xff0000 and self.load(SEQ+32) == 0x106080,
                  "outer deletion")
        if self.when in ("outstanding", "after"):
            v.require(not self.pending and self.load(0x5d3c) == SLOT and self.load(INNER) == POSTER
                      and self.load(HEAD) == POSTER+40 and not self.load(worker)
                      and self.load(SEQ+32) == 0x106080, "independent cleanup")
            if self.when == "after":
                self.complete(transfer, link, late)
                v.require(not self.load(HEAD) and self.load(0x5d40) == INNER, "late completion")
        else:
            v.require(not self.load(HEAD) and self.load(0x5d3c) == INNER, "two releases")
        raise Measured


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    measured = 0
    for order in ("early", "together", "outstanding", "after"):
        class Probe(DeviceWait):
            when = order

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.sent == [0, 1] and r.load(SEQ+32) == 0x106080
                          and len(r.capture) == 1 and not r.completions, "stage advanced")
                measured += 1
            else:
                raise AssertionError("missing cleanup observation")
        print("PASS:", order, "16 starts, outer count at deletion", r.count_at_delete)
    v.require(measured == 64, "transaction coverage")
    print("PASS: 64 measured starts, 32 deletions with a pending device transaction")
    print("LIMIT: shared clock origin, supplied service results and callback timing. No physical latency.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
