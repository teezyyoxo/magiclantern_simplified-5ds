# SPDX-License-Identifier: GPL-2.0-or-later
"""V224. Retire the published USB client and compare the alternate owner."""
from test_startup_usb_client_gate import LOOP, TRACE
from test_startup_usb_client_start import REPORT
from test_startup_usb_pair_close import DISCONNECT, cleanup
from test_startup_usb_sixth_select import FRESH, USB, alternate, row
from test_startup_usb_sixth_switch import NEW, RECORD, TAKE, WAIT, segment, state, stop
from test_usb_replay import run, v


def retired(r, expired=False):
    stop(r)
    prior = [alternate(r, i) for i in (1, 2)]
    usb = row(r, 2)
    calls = [(TAKE, (71, 10000), 9 if expired else 0)]
    if expired:
        calls.append((REPORT, (None, None, 0x18c), 0))
    tail = cleanup(r, NEW, (USB, 192, 196, 194), 190)
    segment(r, WAIT+1, LOOP, [*calls, *DISCONNECT, *tail[1:], TRACE])
    v.require(state(r) == (2, 0, 0, 0) and not r.load(RECORD+32) and not r.load(RECORD+36)
              and r.load(NEW+80) == 0xa5a5a5a5 and r.load(FRESH+80)
              and [alternate(r, i) for i in (1, 2)] == prior
              and row(r, 2) == usb, "separate registrations")


def exercise(r):
    retired(r)


if __name__ == "__main__":
    run("v224", exercise, [], "64 USB client retirements after the generated close")
