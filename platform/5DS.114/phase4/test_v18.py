# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4 V18. Startup response schedules and post-start shutdown."""
from pathlib import Path
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_SP

import test_v17
import verify_v18 as profile
from test_services import STACK
from test_startup_chain import (CORE, LED, NEXT, STATUS, TX, RW, RX, Chain, bundle,
                                expected_pixels, neutral, snapshot, stock, v)


# Samples, not time units. Each pause occurs before the next status read.
PAUSES = (1, 2, 15, 16, 17, 255, 256, 4096, 65536)
NOT_READY = (0, 1, 2, 4, 8, 0x20, 0x40, 0x80, 0xffffffef)
SCHEDULES = (
    ("immediate", 1, 0x10),
    ("pulse", 2, 0x10),
    ("neighbors", 10, 0x11),
    ("mixed", 257, 0x80000030),
    ("all-ones", 4096, 0xffffffff),
    ("resume", 65537, 0x10),
)


class Samples:
    """Exercise the same sample stream in stock and package contexts."""
    def configure(self, case, ready, last, packaged):
        self.case, self.ready, self.last = case, ready, last
        self.packaged = packaged
        self.stops = []
        self.polls = 0
        self.writes = []
        self.dropped = False
        self.read_pc = None

    def status(self, cpu, access, addr, size, value, data):
        v.require(addr == STATUS and size == 4, "unexpected readiness read")
        pc = cpu.reg_read(UC_ARM_REG_PC)
        if not self.read_pc:
            self.read_pc = pc
        v.require(self.read_pc == pc, "unexpected second reader")
        if (self.case == "resume" and len(self.stops) < len(PAUSES)
                and self.polls == PAUSES[len(self.stops)]):
            # No sample is supplied here. Resume the saved PC in place.
            self.stops.append(self.polls)
            cpu.emu_stop()
            return
        self.polls += 1
        sample = self.last if self.polls == self.ready else NOT_READY[(self.polls-1) % len(NOT_READY)]
        cpu.mem_write(STATUS, sample.to_bytes(4, "little"))

    def write(self, cpu, access, addr, size, value, data):
        v.require(size == 4, "device write size")
        if addr == TX and self.case == "pulse":
            # Model loss of readiness after the last read. This does
            # not model whether the peer accepted the subsequent store.
            cpu.mem_write(STATUS, bytes(4))
            self.dropped = True
        self.writes.append((addr, value, self.polls))

    def exchange(self, cpu, entry, end):
        initial = [(LED, 0xd0002, 0)] if self.packaged else []
        for _ in range(len(PAUSES)+1):
            old = len(self.stops)
            cpu.emu_start(entry, end, count=3000000)
            pc = cpu.reg_read(UC_ARM_REG_PC)
            if pc == end:
                break
            v.require(len(self.stops) == old+1 and self.writes == initial and
                      pc == self.read_pc, "unexpected stop or early write")
            if self.packaged:
                v.require(self.sync == [1] and self.load(LED) == 0xd0002 and
                          cpu.mem_read(CORE, len(self.core)) == self.core and
                          not self.invocations, "core started or copy changed while waiting")
            entry = pc | ((cpu.reg_read(UC_ARM_REG_CPSR) >> 5) & 1)
        expected = initial + [(TX, 0x20040, self.ready)]
        if self.packaged:
            expected.append((NEXT, 0, self.ready))
        v.require(pc == end and self.polls == self.ready and self.writes == expected and
                  self.stops == (list(PAUSES) if self.case == "resume" else []) and
                  self.dropped == (self.case == "pulse"), "startup exchange or restart")


def stock_exchange(rom, case, ready, last):
    probe = Samples()
    probe.configure(case, ready, last, False)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0xfe000000, len(rom), RX)
    cpu.mem_write(0xfe000000, rom)
    cpu.mem_map(0x100000, 0x20000, RW)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.mem_map(STATUS & ~4095, 4096, RW)
    cpu.hook_add(UC_HOOK_MEM_READ, probe.status, begin=0xc0000000, end=0xfdffffff)
    cpu.hook_add(UC_HOOK_MEM_WRITE, probe.write, begin=0xc0000000, end=0xfdffffff)
    probe.exchange(cpu, 0xfe025a70, 0xfe025a78)
    return probe


class Startup(Samples, Chain):
    def __init__(self, data, packets, thumb, case, ready, last):
        self.configure(case, ready, last, True)
        super().__init__(data, packets, thumb, ready)

    def drive_loader(self, entry):
        self.exchange(self.cpu, entry, CORE)


def startup(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for case, ready, last in SCHEDULES:
        if dest and case != "resume":
            continue
        reference = stock_exchange(data[0], case, ready, last)
        for thumb in (False, True):
            r = Startup(data, packets, thumb, case, ready, last)
            v.require(r.writes[1:2] == reference.writes and r.stops == reference.stops and
                      not r.handoff_sp % 8, "stock comparison or unaligned handoff")
            r.start(pixels)
            mode = "thumb" if thumb else "arm"
            if dest:
                snapshot(r, pixels, dest, "startup-" + mode, profile.TAG)
            # The recovered application must still service shutdown.
            # The second interrupt below belongs to the later transfer.
            r.prepare(data[0], thumb)
            r.use_timer = thumb
            r.begin()
            r.stall(pixels, "sync" if thumb else "timeout", "timer" if thumb else "busy")
            r.finish()
            v.require(r.handoffs == [0x0100180f], "missing or duplicate shutdown")
            print("PASS: startup", mode, case, "read", ready, "Shoot then one shutdown")
    print("LIMIT: no startup timeout observed through 65536 reads. Peer acceptance and LCD unknown.")


def main(out, rom_path, dest=None, *, profile=profile):
    startup(out, rom_path, dest, profile=profile)
    test_v17.main(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
