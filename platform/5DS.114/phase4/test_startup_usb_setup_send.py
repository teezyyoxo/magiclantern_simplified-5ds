# SPDX-License-Identifier: GPL-2.0-or-later
"""V84. Follow setup transmit gates up to the 1024-byte service boundary."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_services import FAIL, Replay
from test_startup_usb_access_budget import LEVEL, LOG
from test_startup_usb_setup_poll import prepare
from test_startup_usb_status import ACCESS, READ, WRITE
from test_usb_replay import bundle, run, v, verify_v33

SEND, OUT, BUFFER = 0xfe49c90c, 0xfe3df060, 0x400000
HEADER = (SEND, 0xfe49ca3e)
ERROR = (LOG, (0, 6), 0)


def read(index, value):
    return ACCESS, (READ, index, 0), value


def write(index, value):
    return ACCESS, (WRITE, index, value), 0


def gate(index, value):
    return [read(index, value), (LOG, (0, 1, None, None, value), 0)]


def begin(channel, incoming=False):
    return [*gate(29, 1 << channel), write(13, (0x500 if incoming else 0x700) | channel),
            *gate(13, 0x1000)]


def finish(value=0x8b01):
    return [read(13, value), write(13, value & ~0x100)]


def transmit(channel, base, blocks, late=False):
    calls = begin(channel)
    if late:
        calls.append(read(13, 0x1000))
    calls.extend((read(13, 0x8000), write(9, 0x800), write(2, 0x847)))
    if late:
        calls.append(read(27, 0x44))
    calls.append(read(27, 0x10))
    for i in range(blocks):
        if i:
            calls.extend(gate(29, 1 << channel))
        calls.append((OUT, (base+i*1024, 1024, 1, 3), 0))
    return [*calls, *finish()]


def exercise(r):
    prepare(r)
    r.code.append(HEADER)
    for channel, blocks in ((0, 1), (1, 3)):
        args = (channel, blocks*1024, BUFFER)
        for late in (False, True):
            Replay.call(r, SEND+1, args, 0, *transmit(channel, BUFFER, blocks, late), limit=12000)
        r.store(LEVEL, 0)
        Replay.call(r, SEND+1, args, FAIL, (LOG, (0, 3), 0))
        r.store(LEVEL, 1 << 16)


def observe(rom, ranges, services):
    r = Replay(rom)
    prepare(r)
    r.code.extend(ranges)
    r.cpu.hook_del(r.step_hook)
    for pc in (ACCESS, LOG, *services):
        r.cpu.hook_add(UC_HOOK_CODE, r.step, begin=pc, end=pc)
    return r


def limits(rom):
    r = observe(rom, [HEADER], [OUT])
    args = (0, 1024, BUFFER)
    normal = transmit(0, BUFFER, 1)
    for last in (0, 0x8000):
        Replay.call(r, SEND+1, args, FAIL, *begin(0), *([read(13, 0)]*9999),
                    read(13, last), ERROR, limit=31000000)
    Replay.call(r, SEND+1, args, 0, *begin(0), *([read(13, 0)]*9998),
                *normal[5:], limit=31000000)
    for misses, samples in ((9998, [1]), (9999, [1, 2]), (10005, [0x20])):
        Replay.call(r, SEND+1, args, 0, *normal[:8], *([read(27, 0)]*misses),
                    *(read(27, x) for x in samples), *normal[9:], limit=200000)
    print("PASS: three bit-15 boundaries and three register-27 boundaries")


if __name__ == "__main__":
    run("v84", exercise, [], "384 transmit controls")
    limits(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
