# SPDX-License-Identifier: GPL-2.0-or-later
"""V56. Distinguish a local device restart from the startup data copy."""
from itertools import product
from pathlib import Path
import sys

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_MEM_WRITE, UC_MODE_THUMB,
                     UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE)
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_clear import CODE
from test_startup_marker import MARK, Sweep, bundle, stock, v, verify_v33
from test_startup_sweep import FLAG, FLAGS, expected_pixels, LOG

ENTRY, END = 0xfe0a00da, 0xfe0a00ee
SOURCE, FIRST, LAST = 0xfeeaa720, 0x4000, 0x1a770


def startup_copy(rom):
    # Separate CPU and memory for exactly the stock initialized-data copy.
    # Stop before zero-fill and any following startup code.
    cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for address, length in ((0xfe0a0000, 4096), (0xfeea0000, 0x30000)):
        cpu.mem_map(address, length, UC_PROT_READ | UC_PROT_EXEC)
        offset = address-0xfe000000
        cpu.mem_write(address, rom[offset:offset+length])
    cpu.mem_map(FIRST, 0x17000, UC_PROT_READ | UC_PROT_WRITE)
    writes = []

    def record(cpu, access, addr, size, value, data):
        writes.append((cpu.reg_read(UC_ARM_REG_PC), addr, size, value))

    cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=FLAG, end=MARK+3)
    cpu.mem_write(FLAG, (1).to_bytes(4, "little")*2)
    cpu.mem_write(LAST, b"STOP")
    cpu.emu_start(ENTRY | 1, END, count=150000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == END and cpu.mem_read(LAST, 4) == b"STOP"
              and cpu.mem_read(FIRST, LAST-FIRST) == cpu.mem_read(SOURCE, LAST-FIRST),
              "startup copy range")
    v.require(writes == [(0xfe0a00e8, FLAG, 4, 0), (0xfe0a00e8, MARK, 4, 0)]
              and cpu.mem_read(FLAG, 8) == bytes(8), "startup marker reset")


class Restart(Sweep):
    checking_restart = False

    def step(self, cpu, pc, size, data):
        if not self.checking_restart:
            return super().step(cpu, pc, size, data)
        if pc in (LOG, 0xfe3f4440, 0xfe3f4448, 0xfe3ddd88):
            self.pending.append((pc, (), 0))
        elif pc == 0xfe3dd88e:
            self.readiness += 1
            self.pending.append((pc, (0xfe74bda4, 11, 0), 17 if self.readiness == self.restart_target else 0))
        elif pc == 0xfe3f4500:
            self.pauses += 1
            self.pending.append((pc, (10,), 0))
        elif pc == 0xfe3f3e0c:
            level = cpu.reg_read(REGS[1])
            self.reports.append((level, cpu.reg_read(REGS[3]) if level == 0x16 else None))
            self.pending.append((pc, (), 0))
        Replay.step(self, cpu, pc, size, data)

    def sequence(self):
        super().sequence()
        cpu = self.cpu
        saved, code = cpu.context_save(), self.code
        writes = []
        self.readiness = self.pauses = 0
        self.reports = []

        def record(cpu, access, addr, size, value, data):
            writes.append((addr, size, value))

        hook = cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=FLAG, end=MARK+3)
        try:
            self.checking_restart = True
            self.code = CODE
            v.require(self.load(MARK) == self.load(FLAG) == 1, "prior success")
            Replay.call(self, 0xfe3de0a7, (), 0, limit=10000)
            delays = self.restart_target-1 if self.restart_target else 50
            v.require(self.readiness == (self.restart_target or 50) and self.pauses == delays
                      and self.reports == [(3, None), (0x16, delays)], "restart polling")
            v.require(not writes and self.load(MARK) == self.load(FLAG) == 1, "restart markers")
        finally:
            self.checking_restart = False
            self.code = code
            cpu.hook_del(hook)
            cpu.context_restore(saved)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    startup_copy(rom.read_bytes())
    starts = polls = delays = 0
    for attempt in (1, 3, None):
        class Probe(Restart):
            profile_name = "center"
            restart_target = attempt

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            starts += 1
            polls += r.readiness
            delays += r.pauses
        print("PASS:", attempt, "16 starts, polls", r.readiness, "delays", r.pauses)
    v.require((starts, polls, delays) == (48, 864, 832), "restart coverage")
    print("PASS: 48 verified menus, 48 retained markers, one isolated startup copy cleared both words")
    print("LIMIT: simulated registers, polls and delays. No physical reset or restart was requested.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
