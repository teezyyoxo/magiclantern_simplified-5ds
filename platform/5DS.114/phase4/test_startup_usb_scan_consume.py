# SPDX-License-Identifier: GPL-2.0-or-later
"""V120. Carry a reply from the enable scan through the queued client close."""
from test_startup_usb_client_gate import DECODE, LOOP, OWNER, PACKET, receive
from test_startup_usb_client_queue import posted
from test_startup_usb_client_start import TABLE, post
from test_startup_usb_scan_reply import (DRIVER, EVENT, RECORD, WAIT, dispatch, respond, segment)
from test_startup_usb_driver_close import shutdown
from test_startup_usb_status import NATIVE
from test_usb_replay import run, v


def request(r, level):
    respond(r, False)
    r.code.extend([*NATIVE, (0xfe57289e, 0xfe572916), (0xfe310cde, 0xfe310d0c),
                   (0xfe49dcc8, 0xfe49dd32), (0xfe49c67c, 0xfe49c6fa)])
    r.store(TABLE+16, 1)
    r.store(RECORD+44, 0)
    r.store(RECORD+48, 0)
    receive(r, 10)
    segment(r, DECODE+1, 0xfe49dd14, [EVENT, *post(r, 27)])
    dispatch(r, 27, shutdown(level))
    segment(r, 0xfe49dd15, LOOP, [WAIT, *posted(r, PACKET, 3)])
    v.require(r.load(TABLE+8) == r.load(RECORD+48) == r.load(RECORD+44) == 1
              and r.load(PACKET) == 3 and r.load(DRIVER+28) == 7 and r.load(OWNER) == 1,
              "close and retained status")


def exercise(r):
    for level in (False, True):
        request(r, level)


if __name__ == "__main__":
    run("v120", exercise, [], "128 scan replies carried through command 27 to client close")
