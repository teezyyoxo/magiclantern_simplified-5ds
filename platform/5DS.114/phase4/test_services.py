"""Execute selected 5DS.114 Thumb wrappers with synthetic service returns.

Only allowlisted code regions can run. Calls below those wrappers stop at
an expected boundary. No card, file backend, kernel or device is attached.
"""
from collections import deque
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import (Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB,
                     UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE)
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_PC)
from services import SERVICES
from verify import v

REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
STACK, STOP = 0x11f000, 0x11fff0
PATH, BUF, DIR, OUT = 0x100000, 0x101000, 0x102000, 0x103000
FAIL = 0xffffffff


class Replay:
    def __init__(self, rom):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.cpu.mem_map(0x100000, 0x20000, UC_PROT_READ | UC_PROT_WRITE)
        self.cpu.mem_map(0xfe000000, len(rom), UC_PROT_READ | UC_PROT_EXEC)
        self.cpu.mem_write(0xfe000000, rom)
        self.cpu.hook_add(UC_HOOK_CODE, self.step)
        self.code = [(0xfe46da6c, 0xfe46e866)]

    def store(self, addr, value):
        self.cpu.mem_write(addr, struct.pack("<I", value))

    def load(self, addr):
        return v.word(self.cpu.mem_read(addr, 4), 0)

    def step(self, cpu, pc, size, _):
        if any(lo <= pc < hi for lo, hi in self.code):
            return
        v.require(self.pending and self.pending[0][0] == pc, f"unexpected service at {pc:#x}")
        _, args, result = self.pending.popleft()
        sp = cpu.reg_read(UC_ARM_REG_SP)
        v.require(sp % 8 == 0, f"stack alignment at {pc:#x}")
        actual = tuple(cpu.reg_read(r) for r in REGS) + (self.load(sp),)
        for index, expected in enumerate(args):
            if expected is not None:
                v.require(actual[index] == expected, f"argument {index} at {pc:#x}")
        if callable(result):
            result = result(*actual[:len(args)])
        cpu.reg_write(REGS[0], result & FAIL)
        cpu.reg_write(REGS[1], result >> 32 & FAIL)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def call(self, name, args, expected, *calls, wide=False):
        self.pending = deque(calls)
        cpu = self.cpu
        for index, reg in enumerate(REGS):
            cpu.reg_write(reg, args[index] if index < len(args) else 0xdead0000 + index)
        self.store(STACK, args[4] if len(args) > 4 else 0xeeeeeeee)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(SERVICES[name][0] | 1, STOP, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending, name + " dispatch")
        v.require(cpu.reg_read(UC_ARM_REG_SP) == STACK, name + " stack balance")
        result = cpu.reg_read(REGS[0])
        if wide:
            result |= cpu.reg_read(REGS[1]) << 32
        v.require(result == expected, f"{name} returned {result:#x}, expected {expected:#x}")


def check_files(r):
    fd = 7
    for drive in (b"A", b"B"):
        r.cpu.mem_write(PATH, drive + b":/TEST.DAT\0")
        r.call("_FIO_CreateFile", (PATH,), fd, (0xfe1e235a, (PATH,), fd))
        r.call("_FIO_WriteFile", (fd, BUF, 9), 5, (0xfe1e24f4, (fd, BUF, 9), 5))
        r.call("FIO_CloseFile", (fd,), 0, (0xfe1e2454, (fd,), 0))
        r.call("_FIO_OpenFile", (PATH, 0), fd, (0xfe1e2216, (PATH, 0, 0x180), fd))
        r.call("_FIO_ReadFile", (fd, BUF, 9), 4, (0xfe1e24ba, (fd, BUF, 9), 4))
        r.call("_FIO_ReadFile", (fd, BUF, 9), FAIL, (0xfe1e24ba, (fd, BUF, 9), FAIL))
        # AAPCS leaves r1 unused, sends the signed offset in r2:r3 and
        # whence on the stack. Check both halves of the returned position.
        seek = (fd, 0xdead, 0xfffffff0, FAIL, 2)
        pos = 0x100000017
        r.call("FIO_SeekSkipFile", seek, pos,
               (0xfe1e26d6, (fd, None, seek[2], FAIL, 2), pos), wide=True)
        r.call("FIO_CloseFile", (fd,), 0, (0xfe1e2454, (fd,), 0))
        r.call("_FIO_RemoveFile", (PATH,), 0, (0xfe1e241a, (PATH,), 0))
        r.call("_FIO_OpenFile", (PATH, 1), FAIL, (0xfe1e2216, (PATH, 1, 0x180), FAIL))
        r.call("_FIO_CreateFile", (PATH,), FAIL, (0xfe1e235a, (PATH,), FAIL))

    def info(path, ptr):
        r.store(ptr + 4, 0x87654321)
        return 0

    r.store(OUT, 0x12345678)
    r.call("_FIO_GetFileSize", (PATH, OUT), FAIL, (0xfe1e2816, (PATH, None), FAIL))
    v.require(r.load(OUT) == 0x12345678, "failed stat overwrote size")
    r.call("_FIO_GetFileSize", (PATH, OUT), 0, (0xfe1e2816, (PATH, None), info),
           (0xfe1e2908, (PATH, None), 0))
    v.require(r.load(OUT) == 0x87654321, "size at +4")
    r.cpu.mem_write(PATH, b"B:/ML\0")
    r.cpu.mem_write(DIR, b"B\0")
    r.call("_FIO_CreateDirectory", (PATH,), 0, (0xfe1e2576, (PATH,), 0))
    r.call("_FIO_FindFirstEx", (PATH, OUT), DIR, (0xfe1e23d0, (PATH,), 0),
           (0xfe1e2264, (0,), 0), (0xfe1e2dea, (PATH, OUT), DIR))
    r.call("FIO_FindNextEx", (DIR, OUT), 0, (0xfe1e2d10, (DIR, OUT), 0))
    r.call("FIO_FindNextEx", (DIR, OUT), 1, (0xfe1e2d10, (DIR, OUT), FAIL))
    r.call("FIO_FindClose", (DIR,), 0, (0xfe1e2cf2, (DIR,), 0))
    r.cpu.mem_write(PATH, b"Z:/ML\0")
    for name in ("_FIO_OpenFile", "_FIO_CreateFile", "_FIO_GetFileSize",
                 "_FIO_RemoveFile", "_FIO_CreateDirectory", "_FIO_FindFirstEx"):
        r.call(name, (PATH, OUT), 1 if name == "_FIO_FindFirstEx" else FAIL)
    print("PASS: 12 FileIO wrappers, simulated dual-drive calls, failures, short I/O, seek and enumeration")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = Replay(rom)
    check_files(replay)
