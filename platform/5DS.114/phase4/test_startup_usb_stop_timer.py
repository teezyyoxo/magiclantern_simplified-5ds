# SPDX-License-Identifier: GPL-2.0-or-later
"""V157. Resume from the diagnostic and compare a delayed stop with a rejected post."""
from test_startup_usb_client_close import (ALTERNATE, CLOSE, DISCONNECT, LOOP, RELEASE, START_ALT,
                                            STOP, TRACE, dispatch, state)
from test_startup_usb_stop_wait import (DECODE, DRIVER, DROP, OUT, RANGES, RECORD, REPORT, RESET,
                                         TABLE, WAIT, receive, request, segment, stop_post)
from test_usb_replay import run, v


def exercise(r):
    for reject in (False, True):
        request(r, True)
        r.code.extend([*RANGES, (RESET, 0xfe310d94), (0xfe310ec2, 0xfe310efa)])
        r.store(TABLE+24, 49)
        r.store(TABLE+28, 0)
        r.store(DRIVER+48, OUT+512)
        receive(r, 3)
        segment(r, DECODE+1, LOOP, [*DROP, *stop_post(r, reject), (WAIT[0], WAIT[1], 9),
                                    (REPORT, (None, None, 0x18c), 0), *DISCONNECT, CLOSE,
                                    RELEASE, TRACE, ALTERNATE, *START_ALT])
        v.require(state(r) == (1, 1, 0, 2) and not r.load(RECORD+32)
                  and not r.load(DRIVER+8), "alternate selected after report")
        if not reject:
            r.store(0xa9c8, 0)
            dispatch(r, 23, STOP)
            v.require(r.load(0xa9c8) == 1 and state(r) == (1, 1, 0, 2)
                      and not r.load(RECORD+32) and not r.load(DRIVER+8), "late stop")


if __name__ == "__main__":
    run("v157", exercise, [], "128 alternate selections after returning reports and 64 delayed stops")
