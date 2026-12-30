# SPDX-License-Identifier: GPL-2.0-or-later
"""V113. Follow the close path that writes the selector without setup."""
from test_startup_usb_client_gate import BLOCK, DECODE, LOOP, OWNER, PACKET, RECORD, TRACE, supply
from test_startup_usb_client_queue import posted
from test_startup_usb_client_start import enable, segment
from test_startup_usb_selector_choice import ALTERNATE
from test_startup_usb_selector_store import (ALT_STOP, RESET, SET_MODE, TABLE, USB_STOP,
                                             seed, state, watch)
from test_usb_replay import run, v

DISCONNECT = [(0xfe326336, (OWNER-16, OWNER-60), 0),
              (0xfe2e4272, (OWNER-16, 1), 0)]
CLOSE = (0xfe571dfa, (BLOCK,), 0)
RELEASE = (0xfe571b66, (), 0)


def prepare(r, target):
    enable(r)
    r.code.extend([(RESET, 0xfe310d94), (SET_MODE, SET_MODE+6), (0xfe310ec2, 0xfe310efa),
                   (0xfe5728f6, 0xfe5728fa), (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
    r.store(OWNER, 1)
    r.store(TABLE+24, 49)
    seed(r, (2, 2, 2, 2))
    r.store(RECORD+44, int(bool(target)))
    r.store(RECORD+48, target)
    supply(r, 3)


def close(r, target, teardown):
    calls = [(0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0)]
    calls.extend({0: [ALT_STOP, USB_STOP], 1: [USB_STOP], 2: [ALT_STOP]}[target])
    calls.extend([*DISCONNECT, *teardown, TRACE])
    if target == 1:
        calls.append(ALTERNATE)
    if target == 2:
        calls.extend(posted(r, PACKET, 2))
    segment(r, DECODE+1, LOOP, calls)
    v.require(not r.load(RECORD+32) and not r.load(RECORD+44), "client retired")


def exercise(r):
    for target, expected, stores in ((0, (2, 0, 0, 0), []), (1, (1, 1, 0, 2), [1]),
                                     (2, (2, 0, 2, 0), [2])):
        prepare(r, target)
        writes = []
        hook = watch(r, writes)
        try:
            close(r, target, [CLOSE, RELEASE])
            v.require(state(r) == expected and [w[3] for w in writes if not w[1]] == stores,
                      "selector and mode after close")
        finally:
            r.cpu.hook_del(hook)


if __name__ == "__main__":
    run("v113", exercise, [], "192 client closes with 64 direct selector writes to 2")
