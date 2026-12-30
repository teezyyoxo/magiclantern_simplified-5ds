# SPDX-License-Identifier: GPL-2.0-or-later
"""V139. Run event 2 through its register update and interrupt re-enable."""
from test_startup_usb_alt_clear import PIPE, TASK, Replay, finish, install, pending, take
from test_startup_usb_alt_mask import ENTER, EVENT_TWO, EXIT, LEAVE, PORT
from test_startup_usb_client_pending import ALT, EVENT, LOCK, LOG, UNLOCK
from test_usb_replay import run, v

UPDATE, CALLBACK = 0xfe4dd5e0, 0xfe57211b
TRACE = (LOG, (49, 1), 0)


def connect(r):
    pending(r)
    install(r)
    r.code.extend([(EVENT, 0xfe32468e), (UPDATE, 0xfe4dd62a), (0xfe32417e, 0xfe3241ac),
                   (0xfe3241e4, 0xfe324212), (0xfe323edc, 0xfe323ede)])
    r.store(ALT+4, 0)
    r.store(ALT+16, 101)
    Replay.call(r, 0xfe32417f, (CALLBACK, 0), 0)
    Replay.call(r, 0xfe324205, (), None)


def deliver(r, calls, extra=()):
    tail = [ENTER, LEAVE, ENTER, EXIT, *([ENTER, LEAVE]*4), UNLOCK]
    Replay.call(r, TASK+1, (PIPE,), None, *take(r), TRACE, LOCK, *calls, *extra, *tail, finish(r))
    v.require(not (r.load(PORT+4) & EVENT_TWO) and not (r.load(PORT+12) & 1)
              and r.load(PORT+256) & 0x30000 == 0x30000, "unmasked on completion")


def exercise(r):
    for level in (0, 1):
        connect(r)
        r.store(PORT+8, level << 16)
        r.store(PORT+12, 1)
        base = 0x020000d1 if level else 0x100000d1
        deliver(r, [(CALLBACK-1, (0,), 0)])
        v.require([r.load(PORT+i) for i in (0x208, 0x20c)] == [base, base-15]
                  and not (r.load(PORT) & 0x10000), "level-dependent pair")


if __name__ == "__main__":
    run("v139", exercise, [], "128 interrupt to worker deliveries with both level dependent register pairs")
