# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V14 negative control. Withhold expiry until after abort task exit."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from test_v14 import Guard, CLOCK, NODE, TIMERS, LOCK, base, expected_pixels, profile, stock, v


class RetiredRead(Exception):
    """Stop before using any value from the released sequencer."""


def run(out, rom_path):
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    r = Guard(rom, core, symbols, stock(rom))
    pixels = expected_pixels(core, symbols)
    r.start(pixels)
    r.prepare(rom, True)
    r.use_timer = True
    r.begin()
    r.stall(pixels, "sync", "delayed-expiry")
    r.finish()
    # finish() requires the stock queue delete and free calls. The
    # synthetic allocator leaves bytes mapped. Trap the first read.
    v.require(r.load(0x4910) == r.seq and r.load(TIMERS+4) == NODE and
              r.load(CLOCK) > r.load(NODE+20), "expected overdue abort timer")

    def retired(cpu, access, address, size, value, data):
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fd004 and
                  address == r.seq+4 and size == 4, "different retired read")
        raise RetiredRead

    r.cpu.hook_add(UC_HOOK_MEM_READ, retired, begin=r.seq, end=r.seq+35)
    try:
        r.call(0xfe46d9cb, (10000000,), None, *LOCK)
    except RetiredRead:
        v.require(not r.pending and r.load(TIMERS+4) == TIMERS, "timer not unlinked")
        print("LIMIT: V14 delayed abort expiry read the retired sequence at FE0FD004")
        return
    raise AssertionError("V14 negative control did not reproduce the late read")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
