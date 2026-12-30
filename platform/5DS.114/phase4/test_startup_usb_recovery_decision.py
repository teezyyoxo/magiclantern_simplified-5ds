# SPDX-License-Identifier: GPL-2.0-or-later
"""V190. Install both client rows on the alternate driver after a USB close."""
from test_startup_usb_client_reopen import DECODE, LOOP, PACKET, RECORD, alternate, receive, segment
from test_startup_usb_client_sender import ENTER, GIVE, LEAVE, LOG, TAKE
from test_startup_usb_recovery_open import ALT, DRIVER, construct
from test_startup_usb_selector_store import state
from test_startup_usb_selector_switch import FRESH, constructor
from test_usb_replay import run, v

DEFAULT = 0xfe496f25
CLIENT = 0xfe5720e3
COMPLETE = 0xfe5720c1


def row(r, index):
    return tuple(r.load(DRIVER+12+12*index+k) for k in (0, 4, 8))


def attach(r):
    alternate(r, True)
    saved = r.cpu.context_save()
    construct(r, DRIVER, 104)
    r.cpu.context_restore(saved)
    r.store(ALT+24, DRIVER)
    r.store(ALT+8, 0)
    r.code.extend([(0xfe32417e, 0xfe3241ac), (0xfe4d315a, 0xfe4d3176),
                   (0xfe323f48, 0xfe323f4e), (0xfe324030, 0xfe3240ce),
                   (0xfe496ee2, 0xfe496fd2), (0xfe498570, 0xfe498586)])
    before = row(r, 0)
    receive(r, 2)
    calls = constructor(r)
    segment(r, DECODE+1, LOOP, [*calls[:4], (LOG, (49, 1, None, None, 1), 0),
                                (LOG, (49, 1, None, None, 2), 0), *calls[7:],
                                (TAKE, (102, 0), 0), (0xfe4dd2ca, (), 0), *([ENTER, LEAVE]*4),
                                (GIVE, (102,), 0), (LOG, (49, 1), 0), ENTER, (0xfe3f3daa, (7,), 0)])
    v.require(r.load(RECORD+32) == FRESH and r.load(FRESH+64) == DRIVER
              and row(r, 0) == before and row(r, 1) == row(r, 2) == (CLIENT, FRESH, FRESH+40)
              and r.load(DRIVER+4) == COMPLETE and state(r) == (1, 1, 0, 2), "alternate client")


def exercise(r):
    attach(r)


if __name__ == "__main__":
    run("v190", exercise, [], "64 alternate opens with 128 event rows and 64 completion registrations")
