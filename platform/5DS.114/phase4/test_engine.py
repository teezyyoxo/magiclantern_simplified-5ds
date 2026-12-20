"""Compare 5DS.114 cached EDMAC fields with the stock Thumb mirror reader."""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_PROT_EXEC, UC_PROT_READ

from run_fixture import read_image
from test_services import FAIL, Replay
from verify import v

SLOT, BASE, SIZE = 0xa6e8, 0x41d80000, 0x60000
READER = 0xfe416615


def check_engine(rom, elf):
    entry, base, image = read_image(elf)
    r = Replay(rom)
    r.cpu.mem_write(base, image)
    r.cpu.mem_protect(base, 0x10000, UC_PROT_READ | UC_PROT_EXEC)
    r.cpu.mem_map(0xa000, 0x1000, UC_PROT_READ)
    r.cpu.mem_map(BASE, SIZE, UC_PROT_READ)
    r.code = [(base, base + len(image)), (READER - 1, 0xfe416620)]
    reads = []

    def observe(cpu, access, addr, size, value, data):
        reads.append((addr, size))

    for start, length in ((0xa000, 4096), (BASE, SIZE)):
        r.cpu.hook_add(UC_HOOK_MEM_READ, observe, begin=start, end=start + length - 1)

    def check(func, args, result, expected):
        reads.clear()
        r.call(func, args, result)
        v.require(reads == [(a, 4) for a in expected], f"mirror reads {args}: {reads}")

    for pointer in (0, BASE + 4, 0xd0000000, 0xfffffff0):
        r.store(SLOT, pointer)
        check(entry, (1, 0), FAIL, [SLOT])
    r.store(SLOT, BASE)
    for addr in (0, 0xc0f04004, 0xcfffffff, 0xd0000001, 0xd005ffff,
                 0xd0060000, 0xd0084004, FAIL):
        check(entry, (0, addr), FAIL, [])

    def compare(addr, args):
        offset = addr & 0x7ffff
        value = 0xa5000000 | offset
        r.store(BASE + offset, value)
        for func, inputs in ((READER, (addr,)), (entry, args)):
            check(func, inputs, value, [SLOT, BASE + offset])

    for addr in (0xd0000000, 0xd005fffc):
        compare(addr, (0, addr))
    # Independently obtain the base of each channel from the ROM table.
    for first, record, count in ((0, 0, 7), (8, 25, 6), (16, 7, 7), (24, 31, 6)):
        for n in range(count):
            bank = v.word(rom, 0xa35358 + (record + n) * 12)
            for op, field in enumerate((4, 8, 16), 1):
                compare(bank + field, (op, first + n))
    for ch in (7, 14, 15, 23, 30, 31, 32, 40, 256, FAIL):
        for op in (1, 2, 3):
            check(entry, (op, ch), FAIL, [])
    print("PASS: 78 cached fields, mirror bounds, invalid slots, aliases and channels")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    check_engine(rom, Path(sys.argv[2]))
