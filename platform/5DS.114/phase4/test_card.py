"""Trace stock 5DS.114 card reads with a synthetic device and one RAM sector.

The test has no card backend. ML path discovery uses simulated directories
and file sizes. Neither the ML bootblock writer nor a Canon writer runs.
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC

from run_fixture import read_image
from test_dispatch import machine
from verify import v

SLOT, DEV, SECTOR = 0x13448, 0x110000, 0x111000
HANDLE, COUNT = 0x12345678, 0x08000000
CREATE, GET_PART = 0xfe2f3341, 0xfe2bf277
SD_READ, CF_READ = 0xfe2f2d7f, 0xfe2f164d
ALLOC = (0xfe3f43f0, (512,), SECTOR)
FREE = (0xfe3f44c8, (SECTOR,), 0)


def log(group, level, fmt, *args):
    return 0xfe3f4530, (group, level, fmt, *args), 0


def check_device(r, rom):
    for pc, target in ((0xfe2f2718, 0xfe2f2074), (0xfe2f272e, GET_PART - 1),
                       (0xfe2f376c, CREATE - 1), (0xfe2f3792, GET_PART - 1)):
        v.require(v.decode_thumb(rom, pc - 0xfe000000, pc) == ("bl", target),
                  f"stock card call at {pc:#x}")
    v.require(v.word(rom, 0x2f2374) == CF_READ and v.word(rom, 0x2f3628) == SD_READ
              and v.word(rom, 0x2f3478) == SLOT, "CF and SD device records")
    r.code = [(0xfe2f3340, 0xfe2f3478), (0xfe2f36a4, 0xfe2f36be)]
    v.require(r.load(SLOT) == r.load(SLOT + 4) == 0, "SD initial state")
    r.store(SLOT + 4, HANDLE)
    report = log(0x23, 1, 0xfe2f35e0, 2, 0)
    r.call(CREATE, (0, 2, 0), 0, report, log(0x23, 6, 0xfe2f3608))
    v.require(r.load(SLOT) == 0, "null device")
    # Supply a synthetic capacity and stand in for synchronization and identification.
    r.store(DEV + 0x60, COUNT)
    r.call(CREATE, (DEV, 2, 0), DEV, report,
           (0xfe3f44d0, (0xfe2f363c, 0), 7), (0xfe3f44d0, (0xfe2f364c, 1), 8),
           (0xfe28f0fc, (0,), 0), log(0x23, 1, 0xfe2f365c),
           (0xfe28f118, (0,), 20), (0xfe3f44e0, (8, 20), 0),
           (0xfe2f2b66, (), 0), (0xfe2f2a48, (), 0),
           log(0x23, 1, 0xfe2f3698, DEV + 12), log(0x23, 3, 0xfe2f36c0, COUNT),
           (0xfe3f4480, (8,), 0))
    v.require(r.load(SLOT) == DEV and r.load(SLOT + 4) == HANDLE, "SD pointer and handle")
    v.require(r.load(DEV) == SD_READ and r.load(DEV + 0x40) == 1 and
              r.load(DEV + 0x28) == 512, "SD read callback and block size")
    print("PASS: SD constructor, null device, pointer slot, controller handle and block size")


def check_partitions(r):
    # Stock fsuGetPart calls _fsuAbsRead and decodes the first MBR entry
    # inline. The two unaligned little-endian reads use an ARM helper.
    # Only the host injects sector contents. Guest writes here must fault.
    r.cpu.mem_protect(SECTOR, 4096, UC_PROT_READ)
    r.code = [(0xfe2bf276, 0xfe2bf3d0), (0xfe2bf63c, 0xfe2bf664),
              (0xfe2bf174, 0xfe2bf1a2), (0xfe2f2d7e, 0xfe2f2e26),
              (0xfe3f43c0, 0xfe3f43c4), (0x8000af74, 0x8000af94)]
    read = (log(0x23, 2, 0xfe2f2fac, SECTOR, 0),
            (0xfe301980, (HANDLE, SECTOR, 0, 1, 1), 0))
    r.call(GET_PART, (0,), 1, log(0x21, 6, 0xfe2bf510))
    r.store(DEV + 0x40, 0)
    r.call(GET_PART, (DEV,), 1, log(0x21, 6, 0xfe2bf510))
    r.store(DEV + 0x40, 1)
    r.call(GET_PART, (DEV,), 1, (ALLOC[0], (512,), 0), log(0x21, 6, 0xfe2bf530))

    def sector(kind, start, size, active=0, signature=0xaa55):
        data = bytearray(512)
        struct.pack_into("<B3xB3xII", data, 446, active, kind, start, size)
        struct.pack_into("<H", data, 510, signature)
        r.cpu.mem_write(SECTOR, bytes(data))
        return data

    sector(0x0c, 2048, 8192, signature=0)
    r.call(GET_PART, (DEV,), 1, ALLOC, *read, log(0x21, 6, 0xfe2bf588), FREE)
    sector(0xee, 2048, 8192)
    r.call(GET_PART, (DEV,), 1, ALLOC, *read, FREE, log(0x21, 6, 0xfe2bf5ac))
    # Simulate CF at its read boundary. A short read must fail before parsing.
    r.store(DEV, CF_READ)
    cf_args = (DEV, SECTOR, 0, 1)
    r.call(GET_PART, (DEV,), 1, ALLOC, (CF_READ - 1, cf_args, 0),
           log(0x21, 6, 0xfe2bf43c), log(0x21, 6, 0xfe2bf560, 1), FREE)
    v.require(r.load(DEV + 0x64) == 0 and r.load(DEV + 0x24) == COUNT,
              "failed reads changed partition fields")

    for kind, active, start, size, cf in (
            (6, 0, 2048, 16000, True), (0x0b, 0x80, 4096, 65536, False),
            (0x0c, 0, 0x01234567, 0x02345678, False), (7, 0x80, 2048, COUNT - 2048, False),
            (7, 0, COUNT - 64, 65, False)):
        r.store(DEV, CF_READ if cf else SD_READ)
        before = bytes(sector(kind, start, size, active))
        transfer = ((CF_READ - 1, cf_args, 1),) if cf else read
        # An out-of-range end is reported but the routine still returns zero.
        warning = (log(0x21, 0x26, 0xfe2bf7dc, start, size),) if start + size > COUNT else ()
        r.call(GET_PART, (DEV,), 0, ALLOC, *transfer, FREE, log(0x21, 1, 0xfe2bf5d8),
               log(0x21, 1, 0xfe2bf5f0, COUNT, start),
               log(0x21, 5, 0xfe2bf61c, start, size), *warning)
        v.require(r.load(DEV + 0x64) == start and r.load(DEV + 0x24) == size,
                  "partition start and count")
        v.require(r.cpu.mem_read(SECTOR, 512) == before, "sector modified")
    print("PASS: sector zero, FAT16, FAT32, type 07, read failures and capacity warning")


def check_paths(r, elf, rom):
    # FE5BA786 reads the drive property as a word and uses a one-based
    # index into the cluster-size property table at FE9FB4D0.
    v.require(v.word(rom, 0x5baa40) == 0x80040002 and v.word(rom, 0x5baa3c) == 0xfe9fb4d0
              and struct.unpack_from("<3I", rom, 0x9fb4d0) == (0x2010006, 0x2010007, 0x2010008),
              "drive selection and cluster-size IDs")
    entry, base, image = read_image(elf)
    r.cpu.mem_write(base, image)
    r.cpu.mem_protect(base, 0x10000, UC_PROT_READ | UC_PROT_WRITE | UC_PROT_EXEC)
    r.code = [(base, base + len(image)), (0x1d70, 0x1d74), (0x8000704c, 0x80007290)]
    r.cpu.mem_write(0x4bb5, b"\0")  # display already on in the warning paths
    name, selection, result = 0x112000, 0x113000, 0x114000

    def expect(path, value):
        def check(addr):
            v.require(r.cpu.mem_read(addr, len(path) + 1) == path + b"\0",
                      f"expected discovery path {path!r}")
            return value
        return check

    def route(dirs, files, drive, path, cards, expected, length=4):
        calls = []
        for letter in ("A", "B"):
            present = letter in dirs
            calls.append((0xfe46e6ee, (None,), expect(letter.encode() + b":/ML",
                                                     0x115000 if present else 1)))
            if present:
                calls.append((0xfe46e804, (0x115000,), 0))
        if dirs == "AB":
            for letter in ("A", "B"):
                status = 0 if letter in files else 0xffffffff
                calls.append((0xfe46de24, (None,), expect(letter.encode() + b":/AUTOEXEC.BIN", status)))
        if drive is not None:
            r.store(selection, drive)
        r.cpu.mem_write(name, path + b"\0")
        r.cpu.mem_write(result, b"\xa5" * 131)
        r.call(entry, (name, selection if drive is not None else 0, length, result),
               int(cards is None), *calls, limit=15000)
        if cards is None:
            v.require(r.cpu.mem_read(result, 131) == b"\xa5" * 131, "unsafe drive fallback")
            return
        v.require(r.cpu.mem_read(result, 2) == cards, "ML and shooting drives")
        v.require(r.cpu.mem_read(result + 2, len(expected) + 1) == expected + b"\0",
                  f"routed path {expected!r}")
        v.require(r.cpu.mem_read(result + 130, 1) == b"\xa5", "path buffer end")

    route("B", "", 1, b"ML/SETTINGS/TEST.CFG", b"BA", b"B:/ML/SETTINGS/TEST.CFG")
    route("B", "", 1, b"DCIM/100CANON", b"BA", b"A:/DCIM/100CANON")
    route("A", "", 2, b"DCIM/TEST.JPG", b"AB", b"B:/DCIM/TEST.JPG")
    route("AB", "A", 2, b"AUTOEXEC.BIN", b"AB", b"A:/AUTOEXEC.BIN")
    route("AB", "B", 1, b"A:/ML/FONT.DAT", b"BA", b"A:/ML/FONT.DAT")
    route("AB", "AB", 2, b"ML/TEST", None, None)
    route("AB", "", 2, b"ML/TEST", None, None)
    route("", "", None, b"ML/TEST", None, None)
    # Establish the last valid shooting drive independently of failed probes.
    route("A", "", 2, b"DCIM/TEST", b"AB", b"B:/DCIM/TEST")
    for value, length in ((0, 4), (4, 4), (0xffffffff, 4), (1, 1), (1, 8)):
        route("A", "", value, b"DCIM/TEST", b"AB", b"B:/DCIM/TEST", length=length)
    print("PASS: CF and SD discovery, tie breaks, path routing, selection and suffix bounds")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: test_card.py ROM1 card-test.elf")
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = machine(rom)
    check_device(replay, rom)
    check_partitions(replay)
    check_paths(replay, Path(sys.argv[2]), rom)
