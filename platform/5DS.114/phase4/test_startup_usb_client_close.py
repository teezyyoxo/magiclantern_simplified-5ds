# SPDX-License-Identifier: GPL-2.0-or-later
"""V121. Use the close posted by the scan reply to stop the USB driver."""
from test_startup_usb_client_gate import DECODE, TRACE, receive
from test_startup_usb_dispatch import SIGNAL
from test_startup_usb_enable_scan import TRACE as DRIVER_TRACE
from test_startup_usb_scan_consume import DRIVER, LOOP, RECORD, TABLE, WAIT, dispatch, post, request
from test_startup_usb_selector_choice import ALTERNATE
from test_startup_usb_selector_restore import CLOSE, DISCONNECT, RELEASE, RESET, segment
from test_startup_usb_selector_store import state
from test_usb_replay import run, v

DROP = [(0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0), DRIVER_TRACE]
START_ALT = [(0xfe4c3f74, (0,), 0), (0xfe4c3fc4, (), 0),
             (0xfe323e6c, (49, 0), 0), (0xfe3244e8, (), 0)]
STOP = [(0xfe52a552, (49,), 0), (SIGNAL, (71,), 0)]


def stop(r, inactive=False):
    request(r, True)
    r.code.extend([(RESET, 0xfe310d94), (0xfe310ec2, 0xfe310efa), (0xfe49d782, 0xfe49d7cc),
                   (0xfe49df0c, 0xfe49df12)])
    r.store(TABLE+24, 49)
    r.store(TABLE+28, 0)
    if inactive:
        r.store(DRIVER+8, 0)
    receive(r, 3)
    tail = [*DISCONNECT, CLOSE, RELEASE, TRACE, ALTERNATE, *START_ALT]
    if inactive:
        segment(r, DECODE+1, LOOP, [*DROP, *tail])
    else:
        segment(r, DECODE+1, 0xfe49d7b0, [*DROP, *post(r, 23)])
        v.require(not r.load(DRIVER+8) and r.load(TABLE) == 2, "inactive before wait")
        dispatch(r, 23, STOP)
        segment(r, 0xfe49d7b1, LOOP, [WAIT, *tail])
    v.require(state(r) == (1, 1, 0, 2) and not r.load(DRIVER+8)
              and not r.load(RECORD+32), "alternate driver selected")


def exercise(r):
    stop(r)
    stop(r, True)


if __name__ == "__main__":
    run("v121", exercise, [], "128 selector changes to 1 with 64 command 23 completions")
