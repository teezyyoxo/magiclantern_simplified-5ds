# SPDX-License-Identifier: GPL-2.0-or-later
"""V79. Distinguish USB flag observations from writes to the same register."""
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_SP

from test_services import Replay, STACK
from test_startup_usb_access_budget import (ACCESS, DRIVER, LOG, READ, STATUS, WRITE,
                                            accesses, setup)
from test_startup_usb_bus_worker import segment
from test_startup_usb_status import POLL, NATIVE, PIN
from test_usb_replay import run, v

BUS = 0xfe3de25e
READY, REPLY = 0x4000, 0x2000
BOTH = READY | REPLY
# Start of ready check, stop after command write, command.
COMMANDS = ((0xfe49bdd2, 0xfe49bdfa, 2), (0xfe49bee8, 0xfe49bf38, 1),
            (0xfe49bf80, 0xfe49bfd0, 3), (0xfe49c42e, 0xfe49c48e, 12),
            (0xfe49c688, 0xfe49c6da, 16), (0xfe49c712, 0xfe49c746, 5),
            (0xfe49d2d6, 0xfe49d328, 4))
SELECT = (0xfe49fb32, 0xfe49fb96)


def read_flag(value):
    return BUS, (READ, 0x99, 0), value


def command(r, start, end, number):
    # Other flag only, then both. Check the translated register and data.
    segment(r, start | 1, end, [read_flag(REPLY), read_flag(BOTH),
                                (BUS, (WRITE, 0x99, READY), 0),
                                (BUS, (WRITE, 0x90, number), 0)])


def replies(r):
    # Two consumers of bit 13, one with a single result and one with four.
    for answer in (4, 5):
        Replay.call(r, 0xfe49b4e9, (), int(answer != 5),
                    read_flag(READY), read_flag(BOTH), (BUS, (READ, 0x9a, 0), answer),
                    (BUS, (WRITE, 0x99, REPLY), 0))
    segment(r, 0xfe49d139, 0xfe49d1b0, [
        read_flag(READY), read_flag(REPLY),
        *((BUS, (READ, index, 0), index) for index in range(0x9a, 0x9e)),
        (BUS, (WRITE, 0x99, REPLY), 0)])
    # Simultaneous flags, including a rejected status and retry. A fresh
    # read still occurs after every write. No device clear semantics assumed.
    for flags in (BOTH, BOTH | 0xe0):
        calls = []
        for word in (0x10001, 2):
            for op, reg, val, result in accesses(word, 0):
                calls.append((BUS, (op, reg, val), flags if op == READ and reg == 0x99 else result))
        Replay.call(r, STATUS | 1, (), 0, *calls, limit=4000)
        v.require(r.load(DRIVER+28) == 2 and r.load(DRIVER) == 1, "retried status")


def unrelated(r):
    # Same flag register, three different masked low-bit updates.
    for value in (BOTH, BOTH | 0x20, BOTH | 0xc0, 0xffff):
        r.cpu.reg_write(UC_ARM_REG_R4, DRIVER)
        r.store(DRIVER, 0)
        for start, end in ((0xfe49e500, 0xfe49e51c), (0xfe49f446, 0xfe49f460),
                           (0xfe49f874, 0xfe49f8d2)):
            calls = [(BUS, (READ, 0x99, None), value)]
            if value & 0xe0:
                if start == 0xfe49f874:
                    log = (LOG, (0, 6), 0)
                    calls.extend([log, (BUS, (READ, 0x8c, 0), 0), log, log])
                calls.append((BUS, (WRITE, 0x99, value & 0xe0), 0))
            segment(r, start | 1, end, calls)


def exercise(r):
    setup(r)
    # Run the native selector and stop at the lower bus service.
    r.code = [*NATIVE, (PIN, PIN+14), (ACCESS, 0xfe4de334)]
    r.code.extend([(0xfe49b4e8, 0xfe49b51c), (0xfe49d138, 0xfe49d1b0), SELECT,
                   (0xfe49e500, 0xfe49e51c), (0xfe49f446, 0xfe49f460),
                   (0xfe49f874, 0xfe49f8d2)])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    for start, end, number in COMMANDS:
        r.code.append((start, end))
        command(r, start, end, number)
    for selector in (1, 2, 3):
        r.cpu.reg_write(UC_ARM_REG_R5, DRIVER)
        r.store(DRIVER+16, selector)
        command(r, *SELECT, 11+selector)
    replies(r)
    unrelated(r)
    for mask in (READY, REPLY, BOTH):
        for bits in (0, READY, REPLY, BOTH):
            Replay.call(r, POLL | 1, (mask, 0), int((mask & bits) != mask), read_flag(bits))
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == STACK, "balanced fragments")


if __name__ == "__main__":
    run("v79", exercise, [], "640 command checks, 320 reply cases and 1536 mask controls")
