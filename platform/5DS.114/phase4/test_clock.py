"""Replay 5DS.114 time services using a local ROM and synthetic RAM."""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE, UC_PROT_EXEC
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC

from run_fixture import read_image
from test_services import Replay
from verify import v


class CalendarReplay(Replay):
    packet = 0x110000
    sample = 0x110100

    def step(self, cpu, pc, size, data):
        super().step(cpu, pc, size, data)
        if pc == 0xfe3f44e0:
            # At the simulated semaphore wait, deliver the queued result using
            # the real completion callback. Its return resumes the waiting caller.
            cpu.reg_write(UC_ARM_REG_R0, self.load(self.packet + 16))
            cpu.reg_write(UC_ARM_REG_R1, self.sample)
            cpu.reg_write(UC_ARM_REG_PC, self.load(self.packet + 12))


def check_calendar(r, elf):
    entry, base, image = read_image(elf)
    r.cpu.mem_write(base, image)
    r.cpu.mem_protect(base, 0x10000, UC_PROT_READ | UC_PROT_EXEC)
    r.code = [(base, base + len(image)), (0xfe460fa0, 0xfe461008),
              (0xfe45efe8, 0xfe45f036), (0xfe45ee3c, 0xfe45ee62),
              (0xfe460eaa, 0xfe460ed6)]
    leap_day = struct.pack("<10i", 59, 58, 23, 29, 1, 124, 4, 59, 0, -18000)
    cache, manager = 0x22918, 0x110200
    r.cpu.mem_write(cache, leap_day)
    r.cpu.mem_write(r.sample, leap_day)

    def copy(dst, src, size):
        r.cpu.mem_write(dst, bytes(r.cpu.mem_read(src, size)))
        return dst

    # Both runs use the same compiled ARM caller and its bound Thumb symbol.
    r.store(0x5bf8, 0)
    r.cpu.mem_write(0x11e000, b"\xa5" * 4096)
    r.call(entry, (), 0, (0xfe3f44e8, (None, cache, 40), copy))
    r.cpu.mem_write(0x11e000, b"\x5a" * 4096)
    r.cpu.mem_write(cache, bytes(40))
    r.store(0x5bf8, manager)
    r.store(manager + 4, 0x42)
    r.store(0x5c00, 0x44)

    def post(*_):
        mode, zone, callback, dst = struct.unpack("<4I", r.cpu.mem_read(r.packet + 4, 16))
        v.require((mode, zone, callback) == (0, 16, 0xfe460eab), "calendar request")
        v.require(0x11e000 <= dst < 0x11f000, "calendar destination")
        return 0

    r.call(entry, (), 0,
           (0xfe3f4510, (20,), r.packet),
           (0xfe3f4418, (0x42, manager, 2, r.packet, 20), post),
           (0xfe3f44e0, (0x44, 1000), 0),
           (0xfe3f44e8, (None, r.sample, 40), copy),
           (0xfe3f4124, (0x44,), 0),
           (0xfe3f4530, (0, 1, 0xfe461194, 2024, 2), 0))
    print("PASS: ML calendar caller, 40-byte cached and queued paths, date fields and guards")


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    replay = CalendarReplay(rom)
    replay.cpu.mem_map(0x4000, 0x1f000, UC_PROT_READ | UC_PROT_WRITE)
    check_calendar(replay, Path(sys.argv[2]))
