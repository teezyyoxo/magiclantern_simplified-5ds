# SPDX-License-Identifier: GPL-2.0-or-later
"""V125. Complete the selector round trip and observe the next enable."""
from test_startup_usb_client_gate import BLOCK, TEMPLATE, TRACE
from test_startup_usb_client_pending import (DECODE, ENTER, GIVE, LEAVE, LOOP, PACKET, RECORD,
                                             TAKE, WAIT, dispatch, post, posted, receive, sample,
                                             segment, state)
from test_startup_usb_client_reopen import CLEAN
from test_startup_usb_enable_scan import DRIVER, scan
from test_startup_usb_enable_scan import TRACE as DRIVER_TRACE
from test_startup_usb_resume_sources import CALLBACKS, slots
from test_startup_usb_selector_restore import DISCONNECT, SET_MODE
from test_startup_usb_selector_switch import FRESH, constructor
from test_usb_replay import run, v


def cycle(r, first):
    sample(r, 2)
    r.code.extend([(SET_MODE, SET_MODE+6), (0xfe3240f6, 0xfe324146)])
    receive(r, 3)
    tail = [(0xfe496f26, (42,), 0), *CLEAN[1:6], (0xfe3f4520, (FRESH,), 0), *CLEAN[7:]]
    segment(r, DECODE+1, LOOP, [(0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0),
                                (TAKE, (102, 0), 0), ENTER, LEAVE, (0xfe4dd394, (), 0),
                                (0xfe4dd76a, (), 0), (0xfe4dd9d4, (4, 0, 4, 0, 0), 0),
                                (GIVE, (102,), 0), *DISCONNECT, *tail, TRACE, *posted(r, PACKET, 2)])
    v.require(state(r) == (2, 0, 2, 0) and not r.load(DRIVER+8) and not r.load(FRESH+80)
              and not r.load(RECORD+32), "back on USB with inactive driver")
    receive(r, 2)
    segment(r, DECODE+1, 0xfe49d766, [*constructor(r, BLOCK), DRIVER_TRACE, *post(r, 22)])
    before, after = scan(0, 0)
    if first:
        dispatch(r, 22, before+after)
    segment(r, 0xfe49d767, LOOP, [WAIT])
    if not first:
        dispatch(r, 22, before+after)
    v.require(state(r) == (2, 2, 2, 0) and r.load(DRIVER+8) == r.load(RECORD+36) == 1
              and slots(r) == CALLBACKS and r.load(RECORD+32) == BLOCK
              and r.load(BLOCK+80) == r.load(TEMPLATE+80), "reopened with second enable")


def exercise(r):
    cycle(r, True)
    # Supplying wait success ahead of the worker is a comparison only.
    cycle(r, False)


if __name__ == "__main__":
    run("v125", exercise, [], "128 selector round trips and 128 second command 22 posts")
