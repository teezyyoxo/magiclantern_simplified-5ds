# SPDX-License-Identifier: GPL-2.0-or-later
"""V74. Compare two file bases, startup references and RAM copies on 5DS.114."""
from pathlib import Path
import sys

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM, UC_PROT_READ, UC_PROT_EXEC, UC_ERR_READ_UNMAPPED
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R8)

from test_startup_usb_channels import bundle, v, verify_v33

FC, FE, ENTRY = 0xfc000000, 0xfe000000, 0xa0000
RAM = 0x80000800
COPIES = ((0xe9a0e8, 0, 0x3cea), (0xe9ddd4, RAM, 0x8000d14c), (0xeaa720, 0x4000, 0x1a770))
VENEERS = ((0x3f4518, 0x8000af20), (0x3f3fc8, 0x80000f79), (0x3f4478, 0x203d),
           (0x3f4500, 0x1f99), (0x3f4200, 0x20ed))


def machine(rom, base):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(base, len(rom), UC_PROT_READ | UC_PROT_EXEC)
    cpu.mem_write(base, rom)
    cpu.mem_map(0, 0x1b000)
    cpu.mem_map(0x80000000, 0xe000)
    return cpu


def step(cpu, start, count, target):
    # Bit zero specifies entry state. Check both the resulting PC and T bit.
    cpu.emu_start(start, target & ~1, count=count)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == target & ~1
              and (cpu.reg_read(UC_ARM_REG_CPSR) >> 5) & 1 == target & 1,
              f"control transfer from {start:#x}")


def check(rom, base):
    cpu = machine(rom, base)
    entry = base+ENTRY
    step(cpu, entry, 3, entry+13)
    step(cpu, entry+13, 9, entry+0x2f)
    v.require(cpu.reg_read(UC_ARM_REG_R0) == 0 and cpu.reg_read(UC_ARM_REG_R3) == 56,
              "first Thumb loop bounds")
    for site, dest in ((0xa00a4, 0xee2dd), (0xa00fe, 0xee2fd),
                       (0xee31a, 0x3f4518), (0xee36e, 0x3f3fc8)):
        step(cpu, base+site+1, 1, base+dest)

    # Stop after each load. The absolute pointers stay in the FE window.
    for site, reg, expected in ((0xee368, UC_ARM_REG_R1, 0xfe0ee525),
                                (0xf048e, UC_ARM_REG_R2, 0xfe0eeb74),
                                (0xa00b2, UC_ARM_REG_R0, 0xfee9a0e8)):
        step(cpu, base+site+1, 1, base+site+3)
        v.require(cpu.reg_read(reg) == expected and (base == FE) == (base <= expected < base+len(rom)),
                  "absolute target range")
    v.require(rom[0xeeb74:0xeeb7a] == b"1.1.4\0", "version reference")
    for site in (0x20e78, 0x21ad4):
        step(cpu, base+site, 1, base+site+4)
        v.require(cpu.reg_read(UC_ARM_REG_R0) == FE+ENTRY, "absolute boot target")
        if base == FE:
            step(cpu, base+site+4, 1, FE+ENTRY)
    step(cpu, base+0x27470, 1, base+0x27474)
    v.require(cpu.reg_read(UC_ARM_REG_R4) == FC+ENTRY, "ARM FC argument")
    step(cpu, base+0x127b19, 1, base+0x127b1b)
    v.require(cpu.reg_read(UC_ARM_REG_R0) == FC+ENTRY, "Thumb FC argument")
    for i, (src, low, high) in enumerate(COPIES):
        v.require([v.word(rom, 0xa0108+12*i+j) for j in (0, 4, 8)] == [FE+src, low, high],
                  "copy descriptor")
    if base == FC:
        try:
            cpu.emu_start(base+0xa00b3, base+0xa00ee, count=20)
        except UcError as error:
            v.require(error.errno == UC_ERR_READ_UNMAPPED and cpu.reg_read(UC_ARM_REG_PC) == base+0xa00bc
                      and cpu.reg_read(UC_ARM_REG_R0) == 0xfee9a0e8, "unexpected FC stop")
        else:
            raise ValueError("FC-only model did not stop on the first FE source")
        print("PASS: FC-only model follows relative transfers and stops at the unmapped FE source")
        return

    # Execute only the three copy loops. Compare the last whole word and
    # guard the first byte beyond each region, including the halfword tail.
    for _, low, high in COPIES:
        cpu.mem_write(low, bytes([0xa5])*(((high-low+3) & ~3)+1))
    step(cpu, FE+0xa00b3, 300000, FE+0xa00ef)
    for src, low, high in COPIES:
        size = (high-low+3) & ~3
        v.require(cpu.mem_read(low, size) == rom[src:src+size]
                  and cpu.mem_read(low+size, 1) == b"\xa5", "RAM copy and end guard")
    for site, target in VENEERS:
        step(cpu, FE+site, 1, target)
    for offset, reg, width in ((0xea1340, UC_ARM_REG_R1, 2), (0xea1f26, UC_ARM_REG_R8, 4)):
        site = RAM+offset-COPIES[1][0]
        step(cpu, site+1, 1, site+width+1)
        v.require(cpu.reg_read(reg) == FC+ENTRY, "relocated FC reference")
    print("PASS: FE startup, three bounded RAM copies, five veneer destinations and two relocated FC loads")


if __name__ == "__main__":
    image = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for address in (FC, FE):
        check(image, address)
