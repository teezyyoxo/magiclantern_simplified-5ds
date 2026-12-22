"""Compare the retained V7b and V7c images at the first common restart PC."""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_CPSR, UC_ARM_REG_PC)
from verify import CORE, STUBS, v
from test_services import Replay

CASES = (
    ("v7b", "restart", "da96cf316f48988b971dc5845fdca56690c0b6a44797f7b27024a220d7596bf7"),
    ("v7c", "bss-end", "d77971446a1b073e50034843d9c74f321dc6e472fc7989c4da71f8f402806f6e"),
)
BEGIN, JOIN, CACHE = 0x1cc6dc, 0x1cc7dc, 0x1cc8c8
BSS, SP, LAMP = 0x1cca40, 0x400000, 0xd20b089c
OFF, ON = 0xc0003, 0xd0002


def package(root, tag, suffix, digest):
    folder = root / ("prism-" + tag)
    raw = (folder / f"prism-{tag}-{suffix}.bin").read_bytes()
    code = (folder / f"prism-{tag}-core.bin").read_bytes()
    v.require(sha256(raw).hexdigest() == digest and len(code) == 1600 and
              raw[0x104:0x744] == code, "wrong retained package " + tag)
    return raw, code


def compare(cpu, code, rom, tag, seed):
    cpu.mem_map(0x1cc000, 4096)
    cpu.mem_write(CORE, code)
    cpu.mem_write(BSS, bytes([seed]) * 0x204)
    cpu.mem_map(SP - 4096, 4096)
    cpu.mem_map(LAMP & ~4095, 4096)
    for address, length in ((0xfe0a0000, 0x140), (0xfe0ee2fc, 0xa0)):
        cpu.mem_map(address & ~4095, 4096, UC_PROT_READ)
        cpu.mem_write(address, rom[address & 0xffffff:(address & 0xffffff) + length])
    cpu.reg_write(UC_ARM_REG_CPSR, 0xd3 | ((seed & 0x1f) << 27))
    cpu.reg_write(UC_ARM_REG_SP, SP)
    cpu.reg_write(UC_ARM_REG_LR, 0x404040)
    for i in range(13):
        cpu.reg_write(UC_ARM_REG_R0 + i, seed * 65536 + i)
    writes = []

    def monitor(m, kind, addr, size, value, unused):
        fixup = addr - (BSS + 4) in (0xa4, 0xa6, 0xfe, 0x100, 0x15e, 0x160, 0x1b2, 0x1b4)
        word = SP - 64 <= addr < SP or BSS <= addr < BSS + 512 or addr == LAMP
        v.require((fixup and size == 2) or (size == 4 and word), f"unexpected write at {addr:#x}")
        writes.append((addr, value))

    cpu.hook_add(UC_HOOK_MEM_WRITE, monitor)
    regs = [UC_ARM_REG_R0 + i for i in range(13)] + [UC_ARM_REG_SP, UC_ARM_REG_LR,
                                                      UC_ARM_REG_CPSR, UC_ARM_REG_PC]

    def state():
        return (tuple(cpu.reg_read(r) for r in regs), bytes(cpu.mem_read(BSS, 0x204)),
                bytes(cpu.mem_read(LAMP, 4)), bytes(cpu.mem_read(SP - 64, 64)))

    # Run the unmodified busy waits. The host watchdog only bounds the test.
    cpu.emu_start(BEGIN, JOIN, timeout=20000000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == JOIN and cpu.reg_read(UC_ARM_REG_SP) == SP,
              "restart join")
    v.require([x for a, x in writes if a == LAMP] == [OFF, ON] * 4 and
              [(a, x) for a, x in writes if BSS <= a < BSS + 512] ==
              [(a, 0) for a in range(BSS, BSS + 512, 4)], "marker or BSS clear")
    lights = [i for i, (a, x) in enumerate(writes) if a == LAMP]
    clear = [i for i, (a, x) in enumerate(writes) if BSS <= a < BSS + 512]
    v.require(lights[-1] < clear[0] if tag == "v7b" else clear[-1] < lights[0], "order")
    first = state()
    cpu.emu_start(JOIN, CACHE, count=10000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == CACHE, "cache call")
    second = state()
    cpu.emu_start(CACHE, 0x1cc854, count=500000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x1cc854, "cache return")
    return first, second, state()


def wrapper(code, rom):
    r = Replay(rom)
    m = r.cpu
    m.mem_map(CORE & ~4095, 4096)
    m.mem_write(CORE, code)
    m.mem_map(LAMP & ~4095, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.code = [(CORE, BSS)]
    r.store(BSS, 0x840)
    trace = []
    m.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, k, a, n, x, u: trace.append(x),
               begin=LAMP, end=LAMP + 3)

    def canon(*args):
        v.require(trace == [OFF] and r.load(0x1ccc28) == 0x50524901, "pre-init")
        return 0x13579bdf

    waits = []

    def sleep(delay):
        # The state at each call also describes a suspended task if the
        # call never returns and no other code touches the shared lamp.
        v.require(r.load(0x1ccc28) == 0x50524902, "post-init stage")
        waits.append(r.load(LAMP))
        return 0

    args = (17, 34, 51, 68)
    r.call(0x1cc61c, args, 0x13579bdf, (STUBS["init_task"] & ~1, args, canon),
           *[(STUBS["msleep"], (250,), sleep)] * 6)
    v.require(trace == [OFF] + [ON, OFF] * 3 and r.load(0x1ccc28) == 0x50524903,
              "post-init or completion")
    v.require(waits == [ON, OFF] * 3, "state during sleeps")
    return trace


def main(build, rom_path):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    (p, b), (q, c) = [package(build, *case) for case in CASES]
    v.require(p[:0x84] == q[:0x84] and p[0x90:0x104] == q[0x90:0x104] and
              p[0x744:-4] == q[0x744:-4], "different loader beyond label and footer")
    diff = {CORE + i for i in range(0, len(b), 4) if b[i:i+4] != c[i:i+4]}
    v.require(diff == set(range(BEGIN, JOIN, 4)) | {0x1cc860}, "unexpected code delta")
    for seed in (0, 0xa5, 0xff):
        left, right = [compare(Uc(UC_ARCH_ARM, UC_MODE_ARM), code, rom, tag, seed)
                       for tag, code in (("v7b", b), ("v7c", c))]
        v.require(left[0][:3] == right[0][:3] and left[0][3][:-16] == right[0][3][:-16],
                  "join registers, flags, BSS, LED or active stack differ")
        v.require(left[1][:3] == right[1][:3], "pre-cache state")
        v.require(left[2] == right[2], "cache return including old spill")
        for idx in (0, 1, 2):
            spill = [i - 64 for i, (x, y) in enumerate(zip(left[idx][3], right[idx][3])) if x != y]
            print(f"seed {seed:#04x}, PC {left[idx][0][-1]:#x}, differing bytes below SP", spill)
    v.require(wrapper(b, rom) == wrapper(c, rom), "hook trace differs")
    print("PASS: 65 changed words, both orders converge, three seeds, same relocation and init hooks")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
