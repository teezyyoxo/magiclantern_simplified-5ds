# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. Run a real GUI receive before the subscriber returns and vary its slot span."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP
from test_gui_delivery import (GUI, RECORDS, bundle, expected_pixels, neutral, snapshot,
                               stock, tag, v)
from test_ownership import BEGIN, INFO, REQUEST
from test_restored_dispatch import Routed
from test_services import STACK, STOP
from test_v10 import words
import verify_v31

CASES = ("posted", "counted", "wrap", "reuse", "span64", "span65", "ambiguous")


class Paused(Exception):
    pass


class Cut(Routed):
    def boundary(self, cpu, pc, size, case):
        table = self.s["stop_records"]
        v.require(self.load(table) == 2 and not tag(self, self.event_ptr), "expected open publication")
        if case in ("posted", "counted"):
            raise Paused
        # Model other producers moving the cursor after this record. Their
        # independent deliveries have no role in the two stop receives.
        for i in range({"span64": 63, "span65": 64, "ambiguous": 1}[case]):
            slot = self.load(GUI+0x28)
            ptr = RECORDS+16*slot
            cpu.mem_write(ptr, self.event_bytes if case == "ambiguous" else words(0, 8, 0, i))
            self.store(GUI+0x28, (slot+1) % 1025)

    def call(self, name, args, expected, *steps, **options):
        try:
            return super().call(name, args, expected, *steps, **options)
        except Paused:
            cpu = self.cpu
            pc = cpu.reg_read(UC_ARM_REG_PC)
            saved, calls = cpu.context_save(), self.pending
            cpu.hook_del(self.cut)
            self.cut = None
            self.dispatch_stop(self.event_ptr, 2)
            v.require(tag(self, self.event_ptr) == 2 and self.load(self.s["stop_records"]) == 2,
                      "missing label during subscriber preemption")
            cpu.context_restore(saved)
            self.pending = calls
            cpu.emu_start(pc | 1, STOP, count=10000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending and
                      cpu.reg_read(UC_ARM_REG_SP) == STACK and
                      (expected is None or cpu.reg_read(UC_ARM_REG_R0) == expected),
                      "interrupted producer did not return")

    def check(self, case, pixels):
        self.dispatched = []
        self.begin_test(pixels)
        self.begin_cancel(0, False)
        if case == "reuse":
            self.store(GUI+0x28, (self.first-RECORDS)//16)
        if case == "wrap":
            self.store(GUI+0x28, 1024)
        self.prepare_refresh()
        self.cut = None
        if case not in ("wrap", "reuse"):
            pc = 0xfe12b1c2 if case == "posted" else 0xfe12b1ec
            self.cut = self.cpu.hook_add(UC_HOOK_CODE, self.boundary, case, begin=pc, end=pc)
        self.input(0, [BEGIN, INFO, (0xfe52a4cc, (0x8c,), 0),
                       *self.create(REQUEST), *self.producer()], 0)
        if self.cut:
            self.cpu.hook_del(self.cut)
        if case == "wrap":
            v.require(not self.load(GUI+0x28), "missed cursor wrap")
        early = case in ("posted", "counted")
        live = early or case in ("wrap", "span64")
        label = 2 if live else int(case == "reuse")
        v.require(self.load(GUI+12) == 2-int(early) and not self.load(self.s["stop_records"]) and
                  tag(self, self.first) == 1 and tag(self, self.event_ptr) == label and
                  self.load(REQUEST+32) == 0x8000 and not self.fifo, "invalid label or count")
        self.dispatch_stop(self.first, None)
        if not early:
            self.dispatch_stop(self.event_ptr, 2 if live else None)
        if live:
            self.reply(2, True)
        v.require(not self.messages and not self.load(GUI+12) and
                  self.load(REQUEST+32) == (0 if live else 0x8000) and
                  self.ids() == ((2, 0, 2, 0) if live else (2, 2, 1, 0)) and
                  list(self.fifo) == ([0] if live else []), "wrong final state")
        return "current" if live else "pending"


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    flags = (False, True)
    for case, thumb, busy in product(CASES, flags, flags):
        if dest and (thumb or not busy):
            continue
        r = Cut(data, packets, thumb, 0, busy)
        result = r.check(case, pixels)
        if dest:
            snapshot(r, pixels, dest, "slot-"+case, profile.TAG)
        print("PASS: slot", case, thumb, busy, result)
    print("LIMIT: modeled scheduling, cursor advances and slot reuse. No full lap during publication.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
