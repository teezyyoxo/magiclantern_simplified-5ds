# SPDX-License-Identifier: GPL-2.0-or-later
"""V81. Follow diagnostic message 14 from its sleep request to the next receive."""
from unicorn.arm_const import UC_ARM_REG_SP

from test_services import STACK
from test_startup_address_views import COPIES
from test_startup_diagnostic_dispatch import BODY, FSM, RING, ROOT, SLEEP, check, dispatch, words
from test_startup_usb_bus_worker import segment
from test_usb_replay import run, v

BASE, SIZE = 0x80000800, 84
SINK, CURSOR, RECEIVE = 0xfdfa0000, 0xb068, 0x24e2
LIMIT = (2*0x20000)//SIZE
POST_SLEEP = [(SLEEP, 0x1fc4), (0x2f64, 0x2f80), (0x2ae6, 0x2b66),
              (0x1be0, 0x1be4), (0x27e8, 0x27ec), (0x27fc, 0x2812),
              (0x80007892, 0x80007962), (0x800077ce, 0x800077d2),
              (0x8000744a, 0x800074d0), (0x80007dae, 0x80007dd2)]


def fixture(image):
    r = check(image)
    offset, start, end = COPIES[1]
    r.cpu.mem_map(BASE & ~4095, 0xe000)
    r.cpu.mem_write(start, image[offset:offset+end-start])
    r.code = [*r.code, *POST_SLEEP]
    return r


def populate(r, groups, current):
    # Keep the two synthetic record arrays disjoint from the control block.
    r.cpu.mem_write(RING, words(0x4157554b, current))
    for index, values in enumerate(groups):
        offset = 0x100+0x200*index
        r.cpu.mem_write(RING+8+60*index, words(offset, 8, 6, 0, len(values)))
        for i, seq in enumerate(values):
            r.cpu.mem_write(RING+offset+i*SIZE, words(seq, 0)+bytes(SIZE-8))


def outputs(r, expected, result):
    seen = []

    def record(dest, source, length):
        v.require(dest == SINK+len(seen)*SIZE and length == SIZE, "record destination")
        seen.append(r.load(source))
        return result

    # All device, output and logging services stop at their call boundaries.
    # Check arguments only. The indicated destination is never mapped.
    def log(cursor):
        return 0x1d44, (None, cursor, cursor+0x20000, LIMIT, SIZE), 0

    last = log(SINK+SIZE*len(expected))
    steps = [(0x1c40, (18,), 0), (0x1be8, (SINK,), result),
             (0x1be8, (SINK+0x20000,), result), log(SINK),
             *((0x1c50, (None, None, SIZE), record) for _ in expected),
             last, last, last, (0x1284, (BODY,), 0), (0x1c30, (18,), 0)]
    return steps, seen


def finish(r, state, expected, seen):
    v.require(seen == list(expected) and r.load(CURSOR) == SINK+SIZE*len(expected)
              and r.load(ROOT+8) == FSM and r.load(FSM+28) == state
              and r.cpu.reg_read(UC_ARM_REG_SP) == STACK-40, "next diagnostic receive")


def exercise(menu):
    # Keep the copied DryOS code separate from the verified menu.
    r = fixture(bytes(menu.cpu.mem_read(0xfe000000, 0x2000000)))

    def sleep(arg):
        v.require(r.load(arg) == 0 and r.load(arg+4) == 50000000, "50 ms interval")
        return 0

    # Sequence distance must be strictly less than 3120 records.
    for state in (0, 1):
        for groups, current, expected in (([[], []], 10, ()),
                                          ([[2, 7], [4, 8]], 9, (2, 4, 7, 8)),
                                          ([[1, 2], [3]], LIMIT+1, (2, 3))):
            for result in (0, 9):
                dispatch(r, state)
                populate(r, groups, current)
                steps, seen = outputs(r, expected, result)
                segment(r, SLEEP+1, RECEIVE, [(0x1cb0, (None,), sleep), *steps])
                finish(r, state, expected, seen)


if __name__ == "__main__":
    run("v81", exercise, [], "768 diagnostic returns and 1536 simulated record callbacks")
