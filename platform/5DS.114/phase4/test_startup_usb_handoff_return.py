# SPDX-License-Identifier: GPL-2.0-or-later
"""V267. Compare command 27 with and without the signal left by command 22."""
from test_startup_usb_gate_review import (CLIENT, CLOCK, CURRENT, HEAD, OUT, PROGRAM, REGS,
                                         SIGNAL, SWITCH, post)
from test_startup_usb_handoff_expiry import (DONE, QUEUE, REQUEST, WORKER, request, state, until)
from test_startup_usb_handoff_release import order
from test_usb_replay import run, v

TAKE27 = 0xfe49dd14
RETURN27 = 0xfe49dd18


def send(r, credit=True):
    worker = request(r)
    if not credit:
        r.store(DONE+8, 0)
    until(r, REQUEST+1, TAKE27, post(r, 27)[0])
    order(r, CLIENT, WORKER)
    v.require(r.load(OUT) == 27 and not r.load(QUEUE) and r.load(DONE+8) == int(credit)
              and [r.cpu.reg_read(reg) for reg in REGS[:2]] == [SIGNAL, 10000], "27 wait")
    return worker


def returned(r):
    worker = send(r)
    until(r, TAKE27+1, RETURN27)
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(DONE+8) and not r.load(HEAD)
              and r.load(CURRENT) == CLIENT and state(r) == (2, 2, 2, 0), "used 22 signal")
    return worker


def exercise(r):
    returned(r)
    send(r, False)

    def clock(sec, ns):
        r.store(sec, 180)
        r.store(ns, 0)
        return 0

    until(r, TAKE27+1, SWITCH, (CLOCK, (None, None), clock), (PROGRAM, (190, 0), 0))
    v.require(r.load(HEAD) == CLIENT+40 and r.load(DONE) == CLIENT
              and r.load(CURRENT) == WORKER, "worker selected without prior signal")


if __name__ == "__main__":
    run("v267", exercise, [], "64 command 27 waits using the worker signal and 64 zero count controls")
