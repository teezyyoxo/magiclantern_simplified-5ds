# SPDX-License-Identifier: GPL-2.0-or-later
"""V170. Follow the two callback arguments supplied by stage four."""
from test_services import Replay
from test_startup_usb_boot_delivery import LOCK, UNLOCK
from test_startup_usb_boot_retain import BLOCK, CALLBACKS, LOG, SEQ, segment, stage, state
from test_usb_replay import run, v

REGISTER, SET, NOTICE = 0xfe465c12, 0xfe0f11ae, 0xfe0f11b4
DATA, HANDLE = BLOCK+2560, 0x452c
BIT = 0x200000


def install(r):
    stage(r, 0, BLOCK)
    r.code.append((SET, 0xfe0f11dc))
    segment(r, CALLBACKS+1, 0xfe0fceee, [(REGISTER, (None, 1, NOTICE+1, 0, SET+1), 0)])
    Replay.call(r, SET+1, (88,), None)
    v.require(r.load(HANDLE) == 88, "callback handle")


def send(r, value, extra):
    r.store(DATA, value)
    calls = [(0xfe4661f4, (88, 67), 0)]
    if value != 255:
        calls.extend([(0xfe4661c8, (88,), 0), (LOG, (0, 2), 0), *extra])
    Replay.call(r, NOTICE+1, (67, 0, DATA), None, *calls)


def clear(bits):
    return [(LOG, (0, 3, None, 5, bits), 0), LOCK, UNLOCK]


def exercise(r):
    install(r)
    for value in (255, 0, 256):
        r.store(SEQ+32, 0x209000)
        send(r, value, clear(0x209000))
        v.require(r.load(SEQ+32) == (0x209000 if value == 255 else 0x9000)
                  and state(r) == (0, 0, 0, 0), "stage five completion")


if __name__ == "__main__":
    run("v170", exercise, [], "192 callback deliveries with 128 stage five bit clears")
