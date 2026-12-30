# SPDX-License-Identifier: GPL-2.0-or-later
"""V135. Link the alternate event numbers to the pending word."""
from test_startup_usb_alt_queue import ENV, ITEM, Replay, channel, queue
from test_startup_usb_client_queue import ALT
from test_usb_replay import run, v

ROUTE, POOL = 0xfe3249ce, 0x32f00
EVENT_TWO = 1 << 28
EVENTS = ((1 << 25, 0), (1 << 24, 1), (EVENT_TWO, 2), (1 << 30, 3))


def routed(r):
    channel(r)
    if not any(lo <= POOL <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(POOL & ~4095, 4096)
    r.code.append((ROUTE, 0xfe324a8c))
    r.store(ALT+24, 42)
    r.cpu.mem_write(POOL, bytes(12))


def sends(r, flags):
    calls = []
    for mask, event in EVENTS:
        if flags & mask:
            calls.extend(queue(r, event, ITEM+32*event, ENV+16*event))
        if event == 2:
            if flags & EVENT_TWO:
                calls.append((0xfe4969e4, (42,), 0))
            if flags & (1 << 27):
                calls.append((0xfe496a16, (42, flags), 0))
    return calls


def check(r, flags):
    for mask, event in EVENTS:
        if flags & mask:
            item = ITEM+32*event
            v.require([r.load(item+i) for i in range(0, 28, 4)] == [0, 4, 0, 0, 0, 0, event],
                      "group four event")


def exercise(r):
    routed(r)
    for flags in [*(1 << i for i in range(24, 32)), 0xff000000]:
        Replay.call(r, ROUTE+1, (flags, 5), None, *sends(r, flags))
        check(r, flags)


if __name__ == "__main__":
    run("v135", exercise, [], "576 high byte routes with 128 group four event 2 posts")
