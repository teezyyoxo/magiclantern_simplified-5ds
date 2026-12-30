# SPDX-License-Identifier: GPL-2.0-or-later
"""V171. Deliver the registered completion first, between or after both peers."""
from itertools import permutations

from test_services import Replay
from test_startup_usb_boot_delivery import EVENT, POST
from test_startup_usb_boot_select import BIT, LOG, SEQ, clear, install, send, state
from test_usb_replay import run, v

BITS = (0x1000, 0x8000, BIT)


def complete(r, order):
    pending = 0x209000
    for bit in order:
        calls = clear(pending)
        pending ^= bit
        if not pending:
            calls.append((POST, (70, 5), 0))
        if bit == BIT:
            send(r, 0, calls)
        else:
            Replay.call(r, EVENT+1, (SEQ, bit), 0, (LOG, (0, 2), 0), *calls)
        v.require(r.load(SEQ+32) == pending and r.load(SEQ+28) == 5
                  and state(r) == (0, 0, 0, 0), "only final event posts")


def exercise(r):
    install(r)
    for order in permutations(BITS):
        r.store(SEQ+32, 0x209000)
        complete(r, order)


if __name__ == "__main__":
    run("v171", exercise, [], "384 orders of the three stage five completions")
