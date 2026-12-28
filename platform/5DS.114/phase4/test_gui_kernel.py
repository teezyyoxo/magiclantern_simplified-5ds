# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. Pass V31 pointer pairs through the stock DryOS queue operations."""
from itertools import product
from pathlib import Path
import sys

from test_gui_delivery import RECORDS, bundle, expected_pixels, neutral, pair, snapshot, stock, v, verify
from test_post import DEST, GUI as TASK, KERNEL, POST, fixture, machine
from test_v12 import LOCK, RW
import verify_v31

HANDLE, CAPACITY, BUFFER = 0x20004, 1024, 0x108000
BLOCK, POLL = 0xfe3f4498, 0xfe3f42e0
RECEIVE = [(0x800022f0, 0x8000233a), (0x80005552, 0x800055e8),
           (0x1b68, 0x1b6c), (0x304c, 0x30d8), (BLOCK, BLOCK+4),
           (0x30d8, 0x3120), (POLL, POLL+4)]


def queue(rom, pos):
    k = machine(rom)
    k.code = KERNEL + RECEIVE + [(0xfe12b188, 0xfe12b1f0)]
    q = fixture(k, TASK, HANDLE, None)
    k.store(q+16, CAPACITY)
    k.store(q+20, BUFFER)
    k.store(q+24, pos*0x10001)
    return k, q


def read(k, op):
    k.store(DEST+80, 0)
    k.call(op, (HANDLE, DEST+80, 0), 0)
    return k.load(DEST+80)


class Asserted(Exception):
    pass


def full(rom):
    k, q = queue(rom, 0)
    pointers = [RECORDS+i*16 for i in range(CAPACITY)]
    for address in pointers:
        k.call(POST, (HANDLE, address), 0)
    v.require(k.load(q+16) == CAPACITY*0x10001 and not k.load(q+24), "queue not full")
    k.call(POST, (HANDLE, RECORDS+16*CAPACITY), 13)
    k.cpu.mem_map(0x1c000, 0x5000, RW)
    k.store(0x4bb0, HANDLE)
    k.store(0x4ba8, CAPACITY)
    k.store(0x4b8c, CAPACITY)

    def assertion(*args):
        raise Asserted

    try:
        k.call(0xfe12b189, (3, 0x15, 0x1c314, 0), None, *LOCK,
               (0xfe54d084, (None, None, 0x2b9), assertion))
    except Asserted:
        v.require(not k.load(0x4ba8) and k.load(0x4b8c) == CAPACITY and
                  k.load(q+16) == CAPACITY*0x10001 and not k.load(q+24), "full queue changed")
    else:
        raise AssertionError("missing GUI producer assertion")
    for i, ptr in enumerate(pointers):
        v.require(read(k, POLL if i % 2 else BLOCK) == ptr, "queued pointer displaced")
    v.require(k.load(q+16) == CAPACITY and not k.load(q+24), "backlog not drained")
    print("OBSERVED: 1024 queued pointers, post returned 13, GUI producer asserted, backlog intact")


def main(out, rom, dest=None, *, profile=verify_v31):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    full(data[0])
    for thumb, pos, order, first, second in product(
            (False, True), (0, CAPACITY-1), ("fifo", "reverse"), (BLOCK, POLL), (BLOCK, POLL)):
        if dest and (thumb or not pos or first != BLOCK or second != POLL):
            continue
        r, owner = pair(data, packets, pixels, thumb, True, 0, True)
        pointers = [r.first, r.event_ptr]
        if order == "reverse":
            # A control at the post boundary. No inference about sender scheduling.
            pointers.reverse()
        k, q = queue(data[0], pos)
        for address in pointers:
            k.call(POST, (HANDLE, address), 0)
        values = [read(k, first), read(k, second)]
        v.require(values == pointers and k.load(q+16) == CAPACITY and
                  k.load(q+24) == ((pos+2) % CAPACITY)*0x10001, "GUI queue ordering")
        verify(r, owner, values)
        if dest:
            snapshot(r, pixels, dest, "kernel-"+order, profile.TAG)
        print("PASS: queue", thumb, pos, order, hex(first), hex(second))
    print("LIMIT: separate DryOS fixture with no waiting task. GUI dispatch receives its output.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
