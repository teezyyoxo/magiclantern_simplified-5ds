"""Replay a single 5DS.114 dispatch with the compiled ML hook and synthetic tasks."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC
from unicorn.arm_const import UC_ARM_REG_R0

from run_fixture import read_image
from test_services import Replay
from verify import v

SLOT, CURRENT = 0x46ec, 0x44f4
PREV, NEXT, DESC, ARG = 0x110000, 0x110100, 0x110200, 0x110300
STACK_BASE, SIZE = 0x111000, 0x104
FRAME = (STACK_BASE + SIZE - 0x40) & ~7
GUI, TRAMPOLINE = 0xfe12b1f1, 0x80001723


def machine(rom):
    r = Replay(rom)
    rx = UC_PROT_READ | UC_PROT_EXEC
    r.cpu.mem_map(0, 0x4000, rx)
    r.cpu.mem_map(0x4000, 0x17000, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_map(0x80000000, 0xe000, rx)
    for offset in (0xa0108, 0xa0114, 0xa0120):
        source, start, end = struct.unpack_from("<III", rom, offset)
        pos = source - 0xfe000000
        r.cpu.mem_write(start, rom[pos:pos + end - start])
    r.code = []
    return r


def create_task(r):
    # One free task, caller-provided stack with an unaligned upper boundary.
    construct(r, NEXT, GUI, ARG, STACK_BASE, SIZE, 12)
    print("PASS: stock task construction, self pointer, aligned context and Thumb PC")


def construct(r, slot, entry, arg, base, size, priority):
    r.store(0x4680, slot)
    r.store(0x4684, slot)
    r.cpu.mem_write(DESC, struct.pack("<6I3B", 0xffffffff, entry, arg,
                                     base, size, 0, 0, priority, 0))
    r.code = [(0x80001746, 0x8000186c), (0x80002660, 0x80002688),
              (0x80001a3e, 0x80001a52), (0x80001e04, 0x80001e12),
              (0x80006dd8, 0x80006ddc), (0xfe0f782c, 0xfe0f783e)]
    r.call(0x80001747, (DESC,), slot,
           (0x8000703c, (), 0), (0x80007044, (), 0), limit=1000 + 2 * size)
    frame = (base + size - 0x40) & ~7
    for offset, expected in ((12, entry), (16, arg), (28, base), (32, size),
                             (48, slot), (80, frame)):
        v.require(r.load(slot + offset) == expected, f"task field {offset:#x}")
    v.require(r.load(frame + 56) == TRAMPOLINE and r.load(frame + 60) == 0xf3,
              "initial PC and CPSR")
    return r.load(slot + 12), r.load(slot + 16)


def check_dispatch(r, elf):
    entry, base, image = read_image(elf)
    r.cpu.mem_write(base, image)
    r.cpu.mem_protect(base, 0x10000, UC_PROT_READ | UC_PROT_EXEC | UC_PROT_WRITE)
    # Pre-init runs DryosDebugMsg with logging disabled. No device backend.
    r.code = [(base, base + len(image)), (0x268, 0x284), (0x330, 0x33a),
              (0x80000836, 0x8000085e)]
    r.store(0x549c, 0)
    r.store(SLOT, 0x110701)
    r.call(entry, (0,), None)
    v.require(r.load(SLOT) == 0x110701, "preserve existing dispatch hook")
    r.store(SLOT, 0)
    r.call(entry, (0,), None)
    hook = r.load(SLOT)
    replacement = r.cpu.reg_read(UC_ARM_REG_R0)
    v.require(base <= hook < base + len(image) and base <= replacement < base + len(image)
              and hook != replacement, "fixture hook and replacement")

    r.call(hook, (1, PREV, 0), None)
    r.call(hook, (1, PREV, NEXT + 1), None)
    for address, value in ((NEXT + 12, GUI + 4), (NEXT + 48, PREV),
                           (NEXT + 80, 0), (NEXT + 80, FRAME - 8),
                           (NEXT + 28, 0xfffffff0), (NEXT + 32, 32),
                           (FRAME + 56, TRAMPOLINE - 1), (FRAME + 56, GUI),
                           (FRAME + 60, 0x13)):
        old = r.load(address)
        r.store(address, value)
        before = bytes(r.cpu.mem_read(NEXT, 0x54))
        r.call(hook, (4, PREV, NEXT), None)
        v.require(r.cpu.mem_read(NEXT, 0x54) == before, f"unexpected override at {address:#x}")
        r.store(address, old)
    r.call(entry, (1,), replacement)
    r.call(hook, (4, PREV, NEXT), None)
    v.require(r.load(NEXT + 12) == GUI, "late dispatch")
    r.call(entry, (0,), replacement)
    # The stock switch calls ML via the slot and hands off two context pointers.
    r.store(CURRENT, PREV)
    expected = bytearray(r.cpu.mem_read(NEXT, 0x54))
    struct.pack_into("<I", expected, 12, replacement)
    r.call(0x80000837, (NEXT, 4), None, (0x80006e0e, (NEXT + 80, 0, PREV + 80), 0))
    v.require(r.cpu.mem_read(NEXT, 0x54) == expected and r.load(CURRENT) == NEXT,
              "only matching task entry replaced")
    # Stop at the selected entry, interrupt helper and task cleanup.
    r.code = [(0x80001722, 0x80001746)]
    r.call(TRAMPOLINE, (), None, (0x80006f7c, (0,), 0),
           (replacement & ~1, (ARG,), 0), (0x80001674, (NEXT,), 0))
    print("PASS: pre-init, occupied slot, rejected frames, stock dispatch and task argument")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = machine(rom)
    create_task(replay)
    check_dispatch(replay, Path(sys.argv[2]))
