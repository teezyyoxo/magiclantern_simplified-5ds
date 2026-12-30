# SPDX-License-Identifier: GPL-2.0-or-later
"""V108. Follow command 27 from client message 10 to the next close request."""
from test_startup_usb_client_gate import OWNER, PACKET
from test_startup_usb_client_queue import posted
from test_startup_usb_driver_cycle import (DECODE, DRIVER, EVENT, LOOP, RECORD, TABLE, WAIT,
                                           client, dispatch, post, segment)
from test_startup_usb_dispatch import GIVE
from test_startup_usb_status import ACCESS, PIN, READ, WRITE
from test_usb_replay import run, v


def shutdown(level):
    calls = [(PIN, (0xd20b0028,), int(level))]
    if level:
        calls.extend([(ACCESS, (READ, 24, 0), 0), (ACCESS, (READ, 24, 0), 0x4000)])
        calls.extend((ACCESS, (WRITE, reg, word), 0)
                     for reg, word in ((24, 0x4000), (15, 16), (16, 0), (17, 0), (18, 0)))
    return [*calls, (GIVE, (71,), 0)]


def exercise(r):
    for early in (True, False):
        for level in (True, False):
            client(r, 10)
            r.store(OWNER, 1)
            r.code.extend([(0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
            segment(r, DECODE+1, 0xfe49dd14, [EVENT, *post(r, 27)])
            if early:
                dispatch(r, 27, shutdown(level))
            segment(r, 0xfe49dd15, LOOP, [WAIT, *posted(r, PACKET, 3)])
            v.require(r.load(TABLE+8) == 1 and r.load(RECORD+48) == r.load(RECORD+44) == 1
                      and r.load(PACKET) == 3, "client requested close")
            if not early:
                dispatch(r, 27, shutdown(level))
            v.require(r.load(DRIVER+28) == 2 and r.load(PACKET) == 3, "status retained")


if __name__ == "__main__":
    run("v108", exercise, [], "256 command 27 completions and 256 client close packets")
