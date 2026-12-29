# SPDX-License-Identifier: GPL-2.0-or-later
"""V52. Follow all startup requests through FpgaDMA and its completion callback."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

from test_services import STACK, STOP
from test_startup_registration import (FLAGS, LOG, TAKE, DELETE, Registration, bundle,
                                       expected_pixels, stock, v, verify_v33)
from test_startup_poll import FLAG, GPIO

BASE, PORT, POOL = 0x5b24, 0xc8080000, 0x225f8
WAIT, INNER = 0xfe3dd976, 0xfe3de286
IRQ, GIVE = 0xfe3dfda5, 0xfe3f4124
SIZE, GET, PUT, SET = 0xfe3f42e8, 0xfe3f42e0, 0xfe3f4490, 0xfe3f44a8
QUEUES, EVENT = 0x280, 0x290
WORK, FREE, SIDE1, SIDE2, LONG = range(QUEUES, QUEUES+5)
CREATE, POLL = 0xfe3f43f8, 0xfe3f42a0
CODE = [(0xfe3e0314, 0xfe3e03f4), (0xfe3e0598, 0xfe3e07a8), (0xfe4c3f60, 0xfe4c3f6e),
        (0xfe3dfcfe, 0xfe3dfdd6), (0xfe3e0000, 0xfe3e001c), (0xfe3dde5e, 0xfe3ddea0),
        (0xfe3de1d8, 0xfe3de2a8), (0xfe3df7c6, 0xfe3df964), (0xfe3dd5d4, 0xfe3dd5dc),
        (0xfe3dfa7c, 0xfe3dfa7e), (0xfe3dfa9a, 0xfe3dfaa0), (0xfe3dfb66, 0xfe3dfb74),
        (0xfe3dfbba, 0xfe3dfbd2),
        (0xfe3dfc16, 0xfe3dfc1c), (0xfe3dfcf6, 0xfe3dfcfe),
        (0xfe3dd88e, 0xfe3dd9aa), (0xfe3ddb54, 0xfe3ddbe2)]
REPORT = (LOG, (0, 3), 0)
# Descriptor table entry, register number, value. Only the last request reads.
A, B, C, D = 0xfe74be1c, 0xfe74bdb8, 0xfe74bde0, 0xfe74bdcc
REQUESTS = [(A, 0, 17), (A, 1, 0), (B, 1, 255), (B, 2, 0), (C, 1, 1), (C, 6, 0),
            *((C, i, val) for i, val in enumerate((0x50e, 0x601, 0x50e, 0x701, 0x11b, 0,
                                                    0x116, 2, 0x6110, 0x103, 0x50e, 0xb0b), 10)),
            (D, 21, 0)]
CASES = ("ready", "fifth", "exhausted", "status", "timeout")


class Sequence(Registration):
    def produce(self):
        cpu = self.cpu
        for page in (0xd4013000, 0xd20b0000, 0xd209f000, 0xc8040000, 0xd2090000, PORT, 0x22000):
            if not any(lo <= page <= hi for lo, hi, _ in cpu.mem_regions()):
                cpu.mem_map(page, 4096)
        self.copy(BASE, 0xfeeaa720+BASE-0x4000, 0xc4)
        self.store(GPIO, 1 << 16)
        self.store(0xd209066c, 1)
        self.transactions = []
        self.interrupts = 0
        self.engine = None
        original = self.code
        # This test isolates the task bodies. Queue operations and waits
        # are checked at the service interface. The timer test runs DryOS.
        bound = (0xfe465c12, GIVE, TAKE, DELETE, CREATE, GET, SIZE, PUT, SET, POLL, 0xfe3f4360,
                 0xfe3f4378, 0xfe46ebce, 0xfe3f4500, 0xfe3f43c8, 0xfe3f43d0)
        self.code = [(lo, hi) for lo, hi in original if not any(lo <= x < hi for x in bound)]
        try:
            with self.allow(*CODE):
                self.sequence()
        finally:
            self.code = original
        # Complete the actual outer give with the startup semaphore still live.
        self.pending = deque([(0xfe3f4140, (), 0)])
        self.run_to(0xfe0ee859, STOP)
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_SP) == STACK-4096, "worker stack")

    def setup_steps(self):
        steps = [(CREATE, (None, n), 0x300+i) for i, n in enumerate((0, 0, 0, 1, 1))]
        steps.append((0xfe465c12, (None, 4, 0xfe3e02af, 0), 0))
        steps.extend((0xfe3f4470, (None, n), QUEUES+i) for i, n in enumerate((32, 32, 8, 8, 8)))
        steps.extend((PUT, (FREE, POOL+16*i), 0) for i in range(32))
        steps.extend((PUT, (LONG, 0x227f8+28*i), 0) for i in range(8))
        steps.extend([(0xfe3f4368, (None, 0), EVENT), (0xfe3f4360, (None, 21, 0, 0xfe3df7c7, 0), 0x170),
                      (0xfe516b2a, (0xfe3ddc85,), 0)])
        steps.extend((0xfe3f4378, (None, line, handler, 0), 0)
                     for line, handler in ((270, IRQ), (222, 0xfe3dfdd7), (186, 0xfe3e0001)))
        return [*steps, *[(0xfe46587a, (), 0)]*8, (LOG, (0, 3, None, 1), 0), REPORT,
                (0xfe3ddcc2, (), 0), (0xfe3ddd88, (), 0)]

    def response(self, value, error=False, timeout=False):
        cpu = self.cpu
        v.require(cpu.reg_read(UC_ARM_REG_R0) == 0x300 and cpu.reg_read(UC_ARM_REG_R1) == 1000
                  and self.load(PORT+16) == 0 and self.load(PORT+20) == 3, "controller wait")
        if not timeout:
            saved = cpu.context_save()
            self.store(PORT+16, 2 if error else 1)
            self.store(PORT+52, value << 8)
            steps = [(LOG, (0, 22), 0)] if error else []
            self.call(IRQ, (), 0, *steps, (GIVE, (0x300,), 0))
            self.interrupts += 1
            cpu.context_restore(saved)
            v.require(not self.load(PORT+16) and not self.load(PORT+20)
                      and self.load(BASE+16) == error, "interrupt status")
        steps = [(TAKE, (0x300, 1000), 9 if timeout else 0)]
        if error or timeout:
            steps.extend([(0xfe46ebce, (), 0), (0xfe465410, (), 0), (0xfe465410, (), 0),
                          (LOG, (0, 6), 0)])
        return steps

    def preflight(self):
        retries = {"ready": 0, "fifth": 4, "exhausted": 5}.get(self.profile_name, 0)
        self.delays = retries
        self.run_to(0xfe0ee853, WAIT)
        v.require(not self.pending and self.load(BASE+0xc0) == self.load(BASE+0xa8) == 1000
                  and self.load(PORT+12) == 17, "first direct request")
        for attempt in range(retries+1):
            self.pending = deque(self.response(0))
            if attempt:
                self.pending.append((0xfe3f4500, (10,), 0))
            if attempt == 5:
                self.pending.append((LOG, (0, 6), 0))
                break
            self.run_to(WAIT+1, WAIT+4)
            self.run_to(WAIT+5, WAIT)
            v.require(not self.pending and self.load(PORT+12) == 18, "direct read")
        else:
            self.pending = deque(self.response(17))
        self.pending.append(REPORT)

    def service(self, index, ptr, token):
        cpu = self.cpu
        saved = cpu.context_save()
        # Restore the transfer task at its queue scan after each iteration.
        if self.engine is None:
            cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
            entry = 0xfe3df7c7
        else:
            cpu.context_restore(self.engine)
            entry = 0xfe3df7e5

        def put_value(n):
            def write(queue, dest):
                self.store(dest, n)
                return 0
            return write

        self.pending = deque([(SIZE, (WORK, None), put_value(1)), (SET, (EVENT, 4), 0),
                              (SIZE, (SIDE1, None), put_value(0)), (SIZE, (SIDE2, None), put_value(0)),
                              (0xfe3f43d0, (EVENT, 63, 0), 0), (0xfe52a4cc, (135,), 0),
                              *((POLL, (EVENT, mask, None), int(mask != 4)) for mask in (8, 16, 32, 4)),
                              (GET, (WORK, None), put_value(ptr))])
        self.run_to(entry, WAIT)
        table, reg, val = REQUESTS[index]
        v.require(not self.pending and self.load(PORT+12) == (18 if table == D else 17)
                  and self.load(PORT+32) == (reg << 24 | val << 8 | 1)
                  and self.load(PORT+36) == ((0x6000 if table == D else 0x5000) | self.load(table) << 8),
                  "transfer registers")
        last = index == 18
        timeout = self.profile_name == "timeout" and last
        error = self.profile_name == "status" and last
        reply = self.response(0xb0b if last else 0, error, timeout)
        self.pending = deque([*reply, (GIVE, (token,), 0),
                              (0xfe3ddc00, (), 0), (PUT, (FREE, ptr), 0), (GET, (WORK, None), 1),
                              (0xfe3f43c8, (EVENT, 4), 0), *((POLL, (EVENT, n, None), 1) for n in (1, 4, 2)),
                              (0xfe52a552, (135,), 0)])
        self.run_to(WAIT+1, 0xfe3df7e4)
        arg = self.load(ptr+12)
        expected = 0xb0b if last and not timeout else 0
        v.require(not self.pending and self.load(arg) & 0xffff == expected
                  and not self.load(BASE+16) and not self.load(PORT+20), "callback result")
        self.engine = cpu.context_save()
        cpu.context_restore(saved)

    def sequence(self):
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.pending = deque(self.setup_steps())
        self.preflight()
        entry = WAIT+1
        for i, request in enumerate(REQUESTS):
            ptr, token = POOL+16*i, 0x400+i

            def supply(queue, dest):
                self.store(dest, ptr)
                return 0

            def available(queue, dest):
                self.store(dest, 31)
                return 0

            minimum = [] if i else [(LOG, (0, 5, None, 31), 0)]
            self.pending.extend([(CREATE, (None, 0), token), (0xfe3ddc38, (), 0),
                                 (GET, (FREE, None), supply), (SIZE, (FREE, None), available), *minimum,
                                 (PUT, (WORK, ptr), 0), (SET, (EVENT, 4), 0)])
            if i:
                self.run_to(entry, INNER+4)
                entry = INNER+5
            self.run_to(entry, INNER)
            pair = self.load(ptr+4)
            self.transactions.append((self.load(ptr), pair & 0xffff, pair >> 16))
            v.require(not self.pending and self.transactions[-1] == request and self.load(ptr+8) == 0xfe3dd5d5
                      and self.load(self.load(ptr+12)+4) == token, "transaction descriptor")
            self.service(i, ptr, token)
            self.pending = deque([(TAKE, (token, 5000), 0), (DELETE, (token,), 0)])
            if i in (1, 3, 17):
                self.pending.append(REPORT)
            entry = INNER+1
        if self.profile_name == "timeout":
            self.pending.append((LOG, (0, 6, None, 0), 0))
        self.pending.extend([(TAKE, (0x302, 100), 9), (0xfe3ddc38, (), 0), (SET, (EVENT, 32), 0)])
        self.run_to(entry, 0xfe0ee858)
        v.require(not self.pending and self.load(FLAG) == 1 and len(self.transactions) == 19
                  and self.load(BASE+0x30) == 31
                  and self.interrupts == 21+min(4, self.delays)-(self.profile_name == "timeout"),
                  "initialization result")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    starts = 0
    for label in CASES:
        class Probe(Sequence):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            starts += 1
        print("PASS:", label, "16 starts, 19 requests, interrupts", r.interrupts, "delays", r.delays)
    v.require(starts == 80, "sequence coverage")
    print("PASS: 80 verified menus, 1520 transaction callbacks")
    print("LIMIT: supplied device state, clocks, service results, task switches and queue operations.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
