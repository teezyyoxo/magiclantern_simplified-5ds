# SPDX-License-Identifier: GPL-2.0-or-later
"""V252. Follow command 22 from the dispatched envelope to the scan."""
from test_startup_usb_flag_timing import ACCESS, SCAN, WRITE
from test_startup_usb_handoff_decode import CASE22, DONE, START, dispatch, until
from test_usb_replay import run, v

MASK, MODE, CONTROL = 0xd2050040, 0xd20b0858, 0xd4013028
ENTER, LEAVE = 0xfe3f4440, 0xfe3f4448


def setup(r, initial=0x855):
    dispatch(r)
    for page in (MASK & ~4095, CONTROL & ~4095):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(MASK, initial)
    r.store(MODE, 0)
    r.store(CONTROL, 0)
    r.code.extend([(START, 0xfe49ddf0), (SCAN, 0xfe49de54)])
    calls = [(0xfe52a4cc, (49,), 0), (ENTER, (), 7), (LEAVE, (7,), 0),
             (ACCESS, (WRITE, 10, 8), 0), (ACCESS, (WRITE, 8, 0x2001), 0),
             (ENTER, (), 5), (LEAVE, (5,), 0)]
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc, _, _ in calls)]
    until(r, CASE22+1, SCAN, *calls)
    v.require(r.load(MASK) == initial & ~0x800 and r.load(MODE) == 0x80004c
              and r.load(CONTROL) == 60 and not r.load(DONE+8), "setup before scan")


def exercise(r):
    for initial in (0x855, 0x55):
        setup(r, initial)


if __name__ == "__main__":
    run("v252", exercise, [], "128 command 22 register setups with both initial mask states")
