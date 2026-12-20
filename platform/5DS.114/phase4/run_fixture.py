"""Run one isolated ARM test ELF. The fixture returns a failing C line or zero."""
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from verify import v


def read_image(path):
    elf = path.read_bytes()
    v.require(elf[:7] == b"\x7fELF\x01\x01\x01" and
              struct.unpack_from("<HH", elf, 16) == (2, 40), "expected ARM ELF32")
    entry, phoff = struct.unpack_from("<II", elf, 24)
    v.require(struct.unpack_from("<HH", elf, 42) == (32, 1), "expected one segment")
    kind, offset, base, _, size, memsize = struct.unpack_from("<6I", elf, phoff)
    v.require(kind == 1 and base == 0x100000 and base <= entry < base + size and
              offset + size <= len(elf) and size <= memsize <= 0x10000, "test image layout")
    return entry, base, elf[offset:offset + size]


def replay(path, instruction_limit=10000):
    entry, base, image = read_image(path)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(base, 0x20000)
    cpu.mem_write(base, image)
    stop = base + 0x1fff8
    cpu.reg_write(UC_ARM_REG_SP, stop - 8)
    cpu.reg_write(UC_ARM_REG_LR, stop)
    cpu.emu_start(entry, stop, count=instruction_limit)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == stop, "test did not return")
    line = cpu.reg_read(UC_ARM_REG_R0)
    v.require(line == 0, f"{path.name} failed at line {line}")
    print(f"PASS: {path.name}")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    # Includes a disabled delivery and one cleanup for each property event.
    replay(path, 20000 if path.name == "property-test.elf" else 10000)
