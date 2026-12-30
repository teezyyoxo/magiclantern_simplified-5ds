# SPDX-License-Identifier: GPL-2.0-or-later
"""V71. Replay registration, initial delivery, replacement and release on 5DS.114."""
from test_services import Replay
from test_usb_direct_listener import LOG, TABLE
from test_usb_replay import run, v

METHODS = 0xfe9f75a0
ALLOC, FREE, CLEAR = 0xfe3f4508, 0xfe3f4520, 0xfe3f4518
NEW, DROP, BIND = 69, 70, 71
HANDLERS = {NEW: 0xfe25e2f7, DROP: 0xfe25e30b, BIND: 0xfe25e323}
BASE, REQ, OUT, RECORD, SOURCE = (0x382000+i for i in (0, 256, 320, 512, 1536))
GET, NOTIFY = 0x9b68, 0xfe417ec8
# Synthetic callback addresses stop at the service boundary.
CALLS = (0xfe41747f, 0xfe417483)
VALUES = {1: (12, 11), 16: (8, 22), 64: (28, 33)}
REGIONS = [(0xfe25e2f6, 0xfe25e344), (0xfe25dd62, 0xfe25dd64), (0xfe25d6ee, 0xfe25d6f2),
           (0xfe41e518, 0xfe41e61a), (0xfe41e1ae, 0xfe41e1b2), (0xfe418090, 0xfe41809a),
           (0xfe41e7e4, 0xfe41e830), (0xfe2d5348, 0xfe2d535c), (NOTIFY, 0xfe417f08)]


def setup(r, pages=()):
    for page in (0x20000, 0x9000, BASE, *pages):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code = REGIONS.copy()
    r.cpu.mem_write(TABLE, bytes(40))
    r.store(BASE+8, 46)
    r.store(GET, SOURCE)
    for offset, value in VALUES.values():
        r.store(SOURCE+offset, value)


def record(i):
    return RECORD+80*i


def clear(r):
    def zero(dest, length):
        r.cpu.mem_write(dest, bytes(length))
        return dest
    return zero


def handler(r, command, params, result, *calls):
    target = r.load(METHODS+command*8+4)
    v.require(target == HANDLERS[command], "record handler")
    r.store(OUT, 0xffffffff)
    for i, word in enumerate((0, *params, OUT)):
        r.store(REQ+4*i, word)
    Replay.call(r, target, (BASE, REQ), 46, *calls)
    v.require(r.load(OUT) == result, "record operation result")


def allocate(r, i, misses=0):
    addr = record(i)
    r.cpu.mem_write(addr, b"\xff"*76)
    handler(r, NEW, (), addr, *[(ALLOC, (76,), 0)]*misses,
            (ALLOC, (76,), addr), (CLEAR, (addr, 76), clear(r)),
            (LOG, (66, 3, None, addr, i), 0))
    v.require(r.load(TABLE+4*i) == addr and not any(r.cpu.mem_read(addr, 76)), "new slot")


def drop(r, i):
    handler(r, DROP, (record(i),), 0, (FREE, (record(i),), 0),
            (LOG, (66, 3, None, record(i), i), 0))
    v.require(not r.load(TABLE+4*i), "slot released")


def delivery(r, owner, mask, value):
    def receive(context, pointer, data):
        v.require(r.load(pointer) == mask, "delivered mask")
        return 0
    return [(LOG, (66, 3, None, record(owner), owner), 0),
            (CALLS[owner % 2]-1, (100+owner, None, value), receive)]


def bind(r, i, mask, owners):
    calls = []
    for bit, (_, value) in VALUES.items():
        if mask & bit:
            calls.extend(delivery(r, owners[bit], bit, value))
    args = (record(i), mask, CALLS[i % 2], 100+i)
    handler(r, BIND, args, 0, (CLEAR, (record(i), 76), clear(r)), (LOG, (66, 1), 0),
            *calls, (LOG, (66, 3, None, mask, args[2]), 0))
    v.require([r.load(record(i)+4*j) for j in range(4)] == [i+1, *args[1:]], "binding")


def exercise(r):
    setup(r)
    for i in range(10):
        allocate(r, i)
    handler(r, NEW, (), 0, (LOG, (66, 6), 0))
    bind(r, 9, 81, {1: 9, 16: 9, 64: 9})
    bind(r, 3, 16, {16: 3})
    bind(r, 5, 17, {1: 5, 16: 3})
    # Repeating a mask with a different callback cannot replace the old binding.
    handler(r, BIND, (record(3), 16, CALLS[0], 999), 1, (LOG, (66, 6), 0))
    v.require(r.load(record(3)+8) == CALLS[1] and r.load(record(3)+12) == 103, "duplicate")
    for i in (3, 5, 9):
        Replay.call(r, NOTIFY | 1, (16, 7), 0, *delivery(r, i, 16, 7))
        drop(r, i)
        handler(r, DROP, (record(i),), 1, (LOG, (66, 6), 0))
    Replay.call(r, NOTIFY | 1, (16, 7), 0)
    allocate(r, 5, misses=1)
    v.require(not r.load(TABLE+12), "first allocation miss")
    allocate(r, 3)
    bind(r, 3, 16, {16: 3})
    bind(r, 3, 64, {64: 3})
    Replay.call(r, NOTIFY | 1, (16, 7), 0)
    Replay.call(r, NOTIFY | 1, (64, 9), 0, *delivery(r, 3, 64, 9))


if __name__ == "__main__":
    run("v71", exercise, [], "768 allocations, 320 successful bindings and 768 checked deliveries")
