# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Give the registration to the manager before startup records success."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC
from test_first_owner import (InitialValue, Inbox, POINTS, TOKEN, bundle, expected_pixels, neutral,
                              snapshot, stock, v, verify_v30)
from test_services import STACK
from test_startup_services import RECV, SEQ, SCHEDULES
from test_v13 import BEGIN, GUI, INFO, LOG, REQUEST

POINT = {"post": 0xfe465aa2, "return": 0xfe0f2d6c}


class Pause(Exception):
    pass


class StopBeforeGUI(Exception):
    pass


class Inline(InitialValue, Inbox):
    offered = False
    ran = False

    def __init__(self, data, packets, thumb, point, when):
        self.source, self.point, self.when = data[0], point, when
        self.slots, self.skip, self.hold = 0, False, None
        super().__init__(data, packets, thumb, *SCHEDULES[0])

    def register(self, index, count):
        calls = super().register(index, count)
        if index == 3:
            def offer(*args):
                self.offered = True
                return 0
            pc, args, _ = calls[-1]
            calls[-1] = pc, args, offer
        return calls

    def step(self, cpu, pc, size, data):
        if self.offered and not self.ran and pc == POINT[self.point]:
            self.ran = True
            raise Pause
        super().step(cpu, pc, size, data)

    def run_manager(self):
        v.require(not self.load(0x4934) and not self.load(0x4914) and not self.load(0x7384)
                  and not self.load(GUI+0x30), "too late for inline registration")
        self.setup_power(self.source, False)
        if self.when == "quiet":
            self.register_power([])
        else:
            self.code.extend([(0xfe0f2a26, 0xfe0f2a80), (0xfe0f2a9c, 0xfe0f2c36),
                              (0xfe5b9a8a, 0xfe5b9aba),
                              (0xfe12b30c, 0xfe12b3bc), (0xfe13fb34, 0xfe13fb3a)])
            self.abort, self.case = False, "normal"
            self.fifo = deque()
            self.call(0xfe0f2b4d, (0,), 1, BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                      *self.create(REQUEST), (LOG, (0x85, 3), 0), *self.notify(0))
            self.check_first()
            v.require(list(self.fifo) == [0] and not self.load(REQUEST+32),
                      "missing direct reply before GUI creation")
        v.require(self.load(0x4914) == self.load(self.s["lifecycle"]) == TOKEN and
                  not self.load(0x4934) and self.cpu.mem_read(self.s["lifecycle"]+4, 16) == bytes(16),
                  "wrong owner or queued number before return")

    def advance(self, index, services):
        try:
            super().advance(index, services)
        except Pause:
            cpu = self.cpu
            pc = cpu.reg_read(UC_ARM_REG_PC)
            v.require(index == 1 and pc == POINT[self.point], "unexpected pause")
            saved, calls = cpu.context_save(), self.pending
            stack = bytes(cpu.mem_read(STACK-4096, 4100))
            self.stop_at = None
            self.run_manager()
            cpu.context_restore(saved)
            cpu.mem_write(STACK-4096, stack)
            self.pending, self.stop_at = calls, RECV
            cpu.emu_start(pc | 1, 0, count=5000)
            self.stop_at = None
            v.require(cpu.reg_read(UC_ARM_REG_PC) == RECV and not self.pending and
                      self.load(SEQ+28) == 2 and self.load(0x4934) == 1 and
                      self.load(0x4914) == TOKEN, "startup did not return to its wait")
            self.stage_context = cpu.context_save()
            self.stage_stack = bytes(cpu.mem_read(STACK-4096, 4096))
            if self.when != "quiet":
                raise StopBeforeGUI

    def check_subscription(self):
        # The packet has already been freed. Check the retained token.
        v.require(self.ran and self.load(TOKEN+4) == self.s["observe_power"] and
                  self.load(TOKEN+80) == TOKEN, "missing inline subscription")


def main(out, rom, dest=None, *, profile=verify_v30):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb, point, when in product((False, True), POINT, (*POINTS, "quiet")):
        if dest and (thumb or when != "quiet"):
            continue
        try:
            r = Inline(data, packets, thumb, point, when)
        except StopBeforeGUI:
            v.require(when != "quiet", "unexpected shutdown")
        else:
            v.require(when == "quiet", "first request bypassed")
            r.start(pixels)
            if dest:
                snapshot(r, pixels, dest, "inline-"+point, profile.TAG)
        print("PASS: registration inside startup", point, when, thumb)
    print("LIMIT: manager switch supplied. Request tests end before GUI allocation.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
