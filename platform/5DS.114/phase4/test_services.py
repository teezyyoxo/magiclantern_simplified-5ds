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
from services import DMA, SERVICES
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
        self.step_hook = self.cpu.hook_add(UC_HOOK_CODE, self.step)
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

    def call(self, name, args, expected, *calls, wide=False, limit=1000):
        self.pending = deque(calls)
        cpu = self.cpu
        for index, reg in enumerate(REGS):
            cpu.reg_write(reg, args[index] if index < len(args) else 0xdead0000 + index)
        self.store(STACK, args[4] if len(args) > 4 else 0xeeeeeeee)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        if name in DMA:
            entry = DMA[name][0]
        elif name in SERVICES:
            entry = SERVICES[name][0] | 1
        else:
            entry = name
        cpu.emu_start(entry, STOP, count=limit)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending, f"{name} dispatch")
        v.require(cpu.reg_read(UC_ARM_REG_SP) == STACK, f"{name} stack balance")
        result = cpu.reg_read(REGS[0])
        if wide:
            result |= cpu.reg_read(REGS[1]) << 32
        if expected is not None:
            v.require(result == expected, f"{name} returned {result:#x}, expected {expected:#x}")


def check_eventproc(rom):
    r = Replay(rom)
    r.cpu.mem_map(0x5000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    # Include the stock failure return, no-op trace and default descriptor.
    r.cpu.mem_write(0x5394, rom[0xeabab4:0xeabad8])
    r.code = [(0xfe4658ae, 0xfe4658dc), (0xfe4657c8, 0xfe4657d0)]
    r.cpu.mem_write(PATH, b"synthetic\0")
    r.store(0x5398, 0x1234)
    lookup = (0x1234, PATH, STACK - 32)
    r.call("call", (PATH,), FAIL, (0xfe304eea, lookup, FAIL))

    def resolve(handle, name, out):
        v.require(r.load(out) == 0x53b0, "initial event descriptor")
        r.store(out, BUF)
        return 0

    def dispatch(args):
        v.require([r.load(args + i * 4) for i in range(4)] == [11, 22, 33, 44],
                  "variadic arguments across register/stack boundary")
        return 0x12345678

    # Hook the synthetic destination before its first instruction.
    r.cpu.mem_map(0x200000, 0x1000, UC_PROT_READ | UC_PROT_EXEC)
    r.store(BUF + 4, 0x200001)
    r.call("call", (PATH, 11, 22, 33, 44), 0x12345678,
           (0xfe304eea, lookup, resolve), (0x200000, (STACK - 12,), dispatch))
    print("PASS: event lookup miss, argument vector and synthetic result")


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


def check_heap(r, rom):
    # FE0A00C6 copies this TCM region during startup. Use only the
    # allocator, the DMA helpers and their veneers from that copy.
    src, dest, end = struct.unpack_from("<III", rom, 0xa0114)
    v.require((src, dest, end) == (0xfee9ddd4, 0x80000800, 0x8000d14c), "TCM copy")
    r.cpu.mem_map(0x80000000, 0xe000, UC_PROT_READ | UC_PROT_EXEC)
    offset = src - 0xfe000000
    r.cpu.mem_write(dest, rom[offset:offset + end - dest])
    r.cpu.mem_map(0x22000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    r.code = [(0xfe52bd10, 0xfe52bd6c), (0x80005cec, 0x80005e1a),
              (0xfe3f4218, 0xfe3f421c), (0xfe3f401c, 0xfe3f4020)]
    heap, pool, lock = 0x22bdc, 0x104000, 0x201
    # Run the stock heap initializer with a private 4 KiB arena,
    # eight extra header bytes and accounting enabled.
    r.call(0x80005ced, (heap, pool, 4096, 8, 2), 0)
    r.store(heap + 0x24, lock)
    take = (0xfe3f4358, (lock, 0), 0)
    give = (0xfe3f4388, (lock,), 0)
    release = (0xfe3f3cf8, (lock,), 0)
    r.call("_malloc", (0,), 0)
    r.call("_free", (0,), None)
    first = pool + 8 + 16
    second = first + 40
    r.call("_malloc", (23,), first, take, give)
    r.call("_malloc", (40,), second, take, give)
    v.require(r.load(heap + 0x1c) == 96 and r.load(heap + 0x20) == 2, "heap accounting")
    r.call("_malloc", (4096,), 0, take, give, (0xfe4c3e14, (), OUT))
    v.require(r.load(OUT) == 12, "allocation failure status")
    r.call("_free", (first,), None, take, release)
    r.call("_free", (second,), None, take, release)
    v.require(r.load(heap + 0x1c) == r.load(heap + 0x20) == 0, "heap release")
    v.require(r.load(heap + 12) == pool + 8 and r.load(pool + 8) == 4088 and
              r.load(pool + 12) == 0, "free list did not coalesce")
    print("PASS: stock heap initialization, split, exhaustion, accounting and coalescing")


def check_dma(r):
    r.code = [(0xfe3f43f0, 0xfe3f43f4), (0xfe3f44c8, 0xfe3f44cc),
              (0x80009354, 0x80009392)]
    raw, aligned = 0x105008, 0x105020
    # The system allocator and cache service are simulated. The actual
    # firmware wrappers calculate the alignment, alias and back-pointer.
    r.call("_alloc_dma_memory", (33,), aligned | 0x40000000,
           (0x8000701c, (33 + 64,), raw), (0x80006e94, (aligned, 64), 0))
    v.require(r.load(aligned - 4) == raw, "DMA back-pointer")
    r.call("_free_dma_memory", (aligned | 0x40000000,), None,
           (0x80006cfc, (raw,), 0))
    r.call("_alloc_dma_memory", (1024,), 0, (0x8000701c, (1088,), 0))
    r.call("_free_dma_memory", (0,), None)
    print("PASS: DMA alias, 32-byte alignment, original pointer recovery and allocation failure")


def check_suites(r):
    r.cpu.mem_map(0x5000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    r.code = [(0xfe54cb76, 0xfe54cbd2), (0xfe54cc4a, 0xfe54cc72),
              (0xfe4635f0, 0xfe46361c), (0xfe463e6c, 0xfe463eb2),
              (0xfe4633f0, 0xfe463422)]
    suite, a, b = 0x106000, 0x106100, 0x106200
    for i, name in enumerate(("AllocateMemoryResource", "AllocateContinuousMemoryResource",
                              "FreeMemoryResource")):
        # Intercept each distinct callback slot before any manager code runs.
        target = 0xfe001000 + i * 4
        r.store(0x5440 + i * 4, target | 1)
        args = (suite, 0x1235, BUF) if i == 2 else (4096, 0x1235, BUF, 0x50)
        r.call(name, args, 0x42, (target, args, 0x42))
    r.store(0x57b8, PATH)
    r.store(0x57bc, BUF)
    r.store(suite, PATH)
    r.store(suite + 16, suite + 12)
    r.call("GetFirstChunkFromSuite", (suite,), 0)
    r.store(suite + 16, a + 4)
    r.store(a, BUF)
    r.store(a + 8, b + 4)
    r.store(b, BUF)
    r.store(b + 8, suite + 12)
    r.store(a + 24, OUT)
    r.call("GetFirstChunkFromSuite", (suite,), a)
    r.call("GetNextMemoryChunk", (suite, a), b)
    r.call("GetNextMemoryChunk", (suite, b), 0)
    r.call("GetMemoryAddressOfMemoryChunk", (a,), OUT)
    print("PASS: resource dispatch arguments, empty and two-chunk suites, ordinary chunk address")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = Replay(rom)
    check_eventproc(rom)
    check_files(replay)
    check_heap(replay, rom)
    check_dma(replay)
    check_suites(replay)
