# SPDX-License-Identifier: GPL-2.0-or-later
"""V197. Apply queue pressure to the timer entry registered after setup."""
from test_services import Replay
from test_startup_usb_access_budget import LOG, POST
from test_startup_usb_recovery_reopen import SAVED, exercise as returned, state
from test_usb_replay import run, v

ENTRY, MANAGER, JOB = 0xfe2db08f, 0x110000, 0x110100
DATA, FIRST, SECOND = 0x110200, 0x110300, 0x110400


def manager(r):
    returned(r)
    r.code.extend([(ENTRY-1, 0xfe2db0a6), (0xfe4166f4, 0xfe416776),
                   (0xfe4644fe, 0xfe464540), (0xfe464474, 0xfe4644c4), (0xfe464418, 0xfe46441c)])
    r.store(0x5040, MANAGER)
    r.store(MANAGER+4, JOB)
    r.store(MANAGER+8, 70)
    r.store(JOB, r.load(0xfea021ac))
    r.store(JOB+4, 54)
    r.store(JOB+16, 74)


def delivery(r, result=0, fallback=0):
    def inspect(queue, address, *extra):
        v.require([r.load(address+i) for i in range(0, 16, 4)] == [MANAGER, 8, DATA, 24]
                  and not r.load(DATA), "timer submission")
        return fallback if extra else result
    calls = [(0xfe3f4508, (24,), DATA), (0xfe3f4488, (70,), 0),
             (LOG, (51, 1, None, 0, 0), 0), (0xfe3f4510, (16,), FIRST),
             (POST, (74, FIRST), inspect)]
    if result:
        calls.extend([(0xfe3f4520, (FIRST,), 0), (LOG, (51, 6, None, result, 8), 0),
                      (0xfe3f4510, (16,), SECOND), (0xfe3f4390, (74, SECOND, 0), inspect)])
        if fallback:
            calls.extend([(LOG, (0, 6, None, 54, fallback), 0), (0xfe3f4520, (SECOND,), 0)])
    return calls


def exercise(r):
    manager(r)
    trace = (LOG, (51, 3), 0)
    Replay.call(r, ENTRY, (0,), 5, trace, (0xfe3f4508, (24,), 0))
    for result, fallback in ((0, 0), (9, 0), (9, 7)):
        r.store(DATA, 99)
        Replay.call(r, ENTRY, (0,), fallback, trace, *delivery(r, result, fallback))
        v.require(r.load(SAVED) == 76 and state(r) == (2, 2, 2, 0), "timer return")


if __name__ == "__main__":
    run("v197", exercise, [], "256 timer firings including 128 fallback submissions and 64 allocation misses")
