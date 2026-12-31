# SPDX-License-Identifier: GPL-2.0-or-later
"""V271. Identify the first completion to make the stop client ready."""
from test_startup_usb_gate_wake import PIN
from test_startup_usb_handoff_order import (CLIENT, CURRENT, DECODED, DONE, HEAD, OUT, QUEUE,
                                           STOP_PACKET, WORKER, blocked, order, until)
from test_startup_usb_handoff_decode import FREE
from test_startup_usb_handoff_dispatch import ACCESS, NEXT, WRITE, sample
from test_usb_replay import run, v

BEGIN27 = 0xfe49c67c
GIVE27 = 0xfe49c6b0
READY = 0x4000


def begin(r):
    client = blocked(r)
    r.code.append((BEGIN27, 0xfe49c6fa))
    until(r, DECODED+1, BEGIN27, (FREE, (OUT,), 0))
    v.require(r.load(DONE) == CLIENT and r.load(QUEUE+16) == 0x1000a, "23 waiting")
    return client


def writes():
    return [(ACCESS, (WRITE, reg, val), 0) for reg, val in
            ((24, READY), (15, 16), (16, 0), (17, 0), (18, 0))]


def wake(r):
    until(r, GIVE27+1, NEXT)
    order(r, WORKER, CLIENT)
    v.require(r.load(CURRENT) == WORKER and not r.load(DONE) and not r.load(DONE+8)
              and r.load(HEAD) == CLIENT+40 and r.load(STOP_PACKET) == 23
              and r.load(QUEUE+16) == 0x1000a, "27 wakes 23 waiter")


def complete(r):
    client = begin(r)
    v.require(r.load(PIN) == 0x10000, "active controller")
    until(r, BEGIN27+1, GIVE27, sample(24, READY), *writes())
    wake(r)
    return client


def exercise(r):
    complete(r)


if __name__ == "__main__":
    run("v271", exercise, [], "64 command 27 completions waking the stop waiter with command 23 pending")
