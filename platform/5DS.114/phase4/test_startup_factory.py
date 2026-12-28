# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. From the real manager constructor through the stage-zero gate and first stop."""
from collections import deque
from itertools import permutations, product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_SP
from test_registration_order import PM, STATE
from test_power_inbox import LISTS
from test_services import STACK, STOP
from test_startup_services import INBOX, LOCK, LOG, POST, RW, words
from test_startup_order import (MACHINE, Ordered, SEQ, TABLE, Timing, bundle, expected_pixels,
                                neutral, snapshot, stock, v)
from test_v13 import PM_TASK
import verify_v31


class GateReached(Exception):
    """Stop the failed startup before a fixture can supply any further services."""


class Constructed(Timing):
    real_constructor = True
    failure = None
    point = "factory"

    def factory_steps(self, calls):
        return calls

    def signal(self, mask):
        if mask != 0x110:
            return super().signal(mask)
        cpu = self.cpu
        # Require a cold start. Only the constructor may publish the manager.
        v.require(not self.load(0x511c), "preseeded manager")
        v.require(self.load(SEQ+32) == mask and not self.load(STATE), "not a cold start")
        if self.ten_first:
            super().signal(0x10)
        self.code.extend([(0xfe0efc5c, 0xfe0efcca), (0xfe466000, 0xfe466012),
                          (0xfe465de0, 0xfe465e88), (0xfe465fc8, 0xfe466000),
                          (0xfe465b5a, 0xfe465b5e), (0xfe466024, 0xfe466030),
                          (0xfe3509ec, 0xfe350a4c), (0xfe3f44b8, 0xfe3f44bc),
                          (0x23c2, 0x23f8), (0x2338, 0x23c2)])
        cpu.mem_map(0x30000, 4096, RW)

        def post(queue, word):
            self.posts.append(word)
            return 0

        def ready(*args):
            if self.failure:
                v.require(not self.posts and self.load(SEQ+32) & 0x100, "early startup signal")
                return 0
            v.require(self.load(0x511c) == self.manager_addr and self.load(self.manager_addr+4) == PM_TASK and
                      self.load(self.manager_addr+8) == self.load(STATE) == self.machine_addr and
                      self.load(self.machine_addr) == self.load(0x35b4) and
                      cpu.mem_read(self.machine_addr+8, 24) == words(0, 0x2357, TABLE, 27, 1, 0)
                      and self.load(SEQ+32) & 0x100 and not self.posts,
                      "machine unavailable before startup bit")
            return 0

        create = [
            (0xfe464784, (1, 32), PM),
            (0xfe3f4428, (None, 0x14, 0, 512, 0xfe465ab9), PM_TASK),
            (0x10ea, (32,), MACHINE),
            (0xfe2e129c, (), 0), (0xfe2e1320, (), 0), (0xfe3074e4, (), 0),
            (0xfe464784, (1, 1600), PM+0x100),
            (0xfe54b804, (0xfe465d3f, 0), 0), (0xfe46c150, (), 0),
            *[(0xfe46587a, (), 0)]*5]
        if self.failure:
            # The failed allocation, task or buffer return comes from the
            # external service. Keep the stock error checks and cleanup.
            index = {"manager": 0, "task": 1, "buffer": 6}[self.failure]
            addr, args, _ = create[index]
            create = create[:index] + [(addr, args, 5 if index == 1 else 0)]
            if index == 6:
                create.append((0xfe3f4410, (PM_TASK,), 0))
            if index:
                create.append((0xfe3f4520, (PM,), 0))
            create.append((LOG, (0x8b, 6, None, 5), 0))
        self.pending = deque([*self.factory_steps(create),
            (0xfe2537ee, (1, 0x14, 0, 0), ready),
            (0xfe2af748, (0xf1, 13, 1, 7, 248), 0),
            (0xfe0f6918, (), 0), (0xfe5e0efc, (), 0),
            (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK,
            *(self.queue_steps(POST, (INBOX, 0), post) if self.ten_first else [])])
        cpu.reg_write(UC_ARM_REG_R4, 0x451c)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.stop_at = 0xfe0efcca
        cpu.emu_start(0xfe0efc5d, STOP, count=8000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == self.stop_at and not self.pending and
                  cpu.reg_read(UC_ARM_REG_SP) == STACK and
                  self.load(SEQ+32) == (0 if self.ten_first else 0x10), "startup completion order")
        self.stop_at = None
        self.lists = bytes(cpu.mem_read(LISTS, 624))
        cpu.mem_unmap(0x30000, 4096)
        if not self.ten_first:
            v.require(not self.posts, "stage zero posted early")
            super().signal(0x10)
        v.require(self.posts == [0], "missing stage zero")
        if self.failure:
            v.require(self.load(0x511c) == (0 if self.failure == "manager" else PM) and
                      self.load(STATE) == (MACHINE if self.failure == "buffer" else 0) and
                      not self.load(0x4914) and not self.load(self.s["lifecycle"]),
                      "unexpected state at failed startup boundary")
            raise GateReached
        v.require(self.load(STATE) == self.machine_addr, "missing property machine")


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for ten, timing, before, thumb in product(flags, permutations(Ordered.order), flags, flags):
        if dest and (thumb or timing != Ordered.order):
            continue

        class Boot(Constructed):
            ten_first, order = ten, timing
            seen = []

        r = Boot(data, packets, thumb, 0, True)
        if before:
            r.install()
        r.begin_test(pixels)
        r.exercise("queued", True, 0, 0)
        v.require(r.published and tuple(r.seen) == timing, "incomplete startup")
        point = "before" if before else "during"
        label = "first" if ten else "last"
        if dest:
            snapshot(r, pixels, dest, f"factory-{label}-{point}", profile.TAG)
        print("PASS: stock factory", label, point, timing, thumb)
    if not dest:
        for failure_point, ten, thumb in product(("manager", "task", "buffer"), flags, flags):
            class Failed(Constructed):
                failure, ten_first = failure_point, ten

            try:
                Failed(data, packets, thumb, 0, True)
            except GateReached:
                print("OBSERVED: stage zero posted after", failure_point, "failure", ten, thumb)
            else:
                raise AssertionError("missing startup boundary")
    print("LIMIT: service returns, task scheduling and bit 0x10 are modeled.")
    print("LIMIT: failed starts stop at stage-zero post before GUI or subscriber creation.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
