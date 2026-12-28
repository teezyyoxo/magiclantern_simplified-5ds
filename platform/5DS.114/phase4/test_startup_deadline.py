# SPDX-License-Identifier: GPL-2.0-or-later
"""V50. Compare the device worker's return with the outer startup deadline."""
from collections import deque
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_R0, UC_ARM_REG_R2

from test_startup_poll import (FLAG, FLAGS, Poll, bundle, expected_pixels, stock, v, verify_v33)
from test_startup_queue import PNG, SEQ, neutral, snapshot
from test_startup_registration import CURRENT, HANDLE, OWNER, POSTER, SLOT, SWITCH


CASES = tuple(product(("wake", "before", "after"), (20001, 0)))


class Diagnostic(Exception):
    """Stop at the first diagnostic boundary without assuming its disposition."""


class Deadline(Poll):
    scenario = "timeout"
    phase = "after"
    ready_on = 20001
    delayed = None

    @property
    def count_at_delete(self):
        return int(self.phase == "before")

    def step(self, cpu, pc, size, data):
        if self.polling:
            if pc == 0xfe3f4500:
                v.require(self.reads == 20000 and cpu.reg_read(UC_ARM_REG_R0) == 100
                          and self.load(0xd20b0a10) == self.load(0xd20b0a0c) == 0xc0003, "poll midpoint")
            if pc == 0x1cb0:
                ptr = cpu.reg_read(UC_ARM_REG_R0)
                v.require(self.load(ptr) == 0 and self.load(ptr+4) == 100000000, "delay conversion")
                self.delayed = True
            if pc == 0xfe0ee85c:
                v.require(self.load(CURRENT) == POSTER and self.load(FLAG) == bool(self.ready_on)
                          and self.reads == (self.ready_on or 40000) and self.delayed
                          and cpu.reg_read(UC_ARM_REG_R0) == self.handle, "worker result")
            if pc == 0x1a4c:
                self.give_status = cpu.reg_read(UC_ARM_REG_R0)
            if pc == 0x1da4:
                v.require(self.phase == "after" and cpu.reg_read(UC_ARM_REG_R2) == 0x165
                          and self.give_status == 0xffffffff and self.load(0x5d3c) == SLOT
                          and self.load(SLOT+20) & 0xffffff == 0xff0000, "give diagnostic")
                raise Diagnostic
        super().step(cpu, pc, size, data)

    def call(self, name, args, expected, *calls, **opts):
        if name == 0xfe0ee853:
            calls = list(calls)
            pos = calls.index((0xfe3f4500, (100,), 0))
            calls[pos] = (0x1cb0, (None,), 0)
            with self.allow((0xfe3f4500, 0xfe3f4504), (0x1f98, 0x1fc4)):
                return super().call(name, args, expected, *calls, **opts)
        return super().call(name, args, expected, *calls, **opts)

    def run_to(self, start, end):
        super().run_to(start, end)
        if end == SWITCH:
            v.require(self.load(SLOT) == OWNER, "wait placement")
        if self.scenario != "timeout" or end != (0xfe0f0972 if self.phase == "before" else 0xfe0f0988):
            return
        cpu = self.cpu
        saved, tail = cpu.context_save(), self.pending
        v.require(self.load(HANDLE) == self.handle and self.load(CURRENT) == OWNER
                  and self.load(OWNER+72) & 255 == 254 and not self.load(0x468c)
                  and len(self.capture) == 1, "deadline boundary")
        # Supply a context change after the timed wait. The worker runs the
        # same initialization code as V49 with simulated input and time.
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        worker = self.set_ready(POSTER, 17)
        self.store(CURRENT, POSTER)
        self.store(CURRENT+12, worker)
        self.pending = deque()
        self.produce()
        v.require(self.phase == "before" and not self.give_status and self.load(SLOT+8) == 1
                  and self.load(OWNER+72) & 255 == 254, "worker return")
        cpu.mem_write(worker, bytes(8))
        self.store(CURRENT, OWNER)
        self.store(CURRENT+12, self.row)
        cpu.context_restore(saved)
        self.pending = tail


def check_frames(dest):
    names = {f"v50-{heap}-{phase}-{'ready' if edge else 'limit'}.png"
             for heap in ("nested", "fallback") for phase, edge in CASES if phase != "after"}
    v.require({p.name for p in dest.iterdir()} == names, "V50 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = diagnostics = 0
    for when, edge in CASES:
        class Probe(Deadline):
            scenario = "wake" if when == "wake" else "timeout"
            phase, ready_on = when, edge

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Diagnostic:
                v.require(when == "after" and r.load(SEQ+32) == 0x106080 and r.sent == [0, 1]
                          and not r.completions and len(r.capture) == 1, "diagnostic stage")
                diagnostics += 1
            else:
                v.require(when != "after" and not r.give_status and r.depth == 17, "unexpected continuation")
                r.finish_start(pixels)
                menus += 1
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{when}-{'ready' if edge else 'limit'}", "v50")
        print("PASS:", when, "16 starts, samples", r.reads, "device flag", r.load(FLAG))
    v.require((menus, diagnostics) == (64, 32), "deadline coverage")
    if dest:
        check_frames(dest)
    print("PASS: 96 starts, 64 verified menus and 32 diagnostic stops after cleanup")
    print("LIMIT: supplied service returns, register samples, transitions and deadline. No physical timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
