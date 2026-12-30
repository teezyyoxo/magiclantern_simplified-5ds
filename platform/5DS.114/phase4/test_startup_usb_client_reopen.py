# SPDX-License-Identifier: GPL-2.0-or-later
"""V122. Follow alternate initialization to the installed state callback."""
from test_startup_usb_access_budget import LOG
from test_startup_usb_client_close import (ALTERNATE, DECODE, DISCONNECT, DROP, LOOP, RECORD,
                                            RESET, START_ALT, STOP, TABLE, TRACE, WAIT, dispatch,
                                            post, receive, request, segment, state)
from test_startup_usb_client_gate import BLOCK, PACKET
from test_startup_usb_client_queue import ALT, CALLBACK, posted, start
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_usb_replay import run, v

POOL = 0x32f00
CLEAN = [(0xfe49b83a, (42,), 0), (0xfe3111ee, (42, 1), 0),
         (0xfe326604, (94,), 0), (0xfe30627a, (96,), 0), (0xfe326f0e, (92,), 0),
         (0xfe326cce, (), 0), (0xfe3f4520, (BLOCK,), 0),
         (0xfe3f3dc0, (90, 1), 0), (0xfe3f43e0, (90,), 0)]


def alternate(r, warm=False):
    # Retain the state registration. The two initial packets are outside this queue replay.
    start(r, 0, 1)
    request(r, True)
    v.require(r.load(ALT+48) == CALLBACK, "alternate state callback")
    for page in (POOL & ~4095, 0xd6000000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(RESET, 0xfe310d94), (0xfe310ec2, 0xfe310efa), (0xfe49d782, 0xfe49d7cc),
                   (0xfe49df0c, 0xfe49df12), (0xfe571dfa, 0xfe571e4c), (0xfe571b66, 0xfe571b84),
                   (0xfe572f0c, 0xfe572f1c), (0xfe323e6c, 0xfe323edc), (0xfe3244e8, 0xfe324536),
                   (0xfe324212, 0xfe324248), (CALLBACK-1, 0xfe5729c2)])
    r.store(RECORD, 0)
    r.store(TABLE+24, 49)
    r.store(TABLE+28, 0)
    r.store(ALT+12, int(warm))
    if warm:
        for offset, value in ((16, 101), (20, 102), (24, 42), (28, 49)):
            r.store(ALT+offset, value)
    receive(r, 3)
    segment(r, DECODE+1, 0xfe49d7b0, [*DROP, *post(r, 23)])
    dispatch(r, 23, STOP)
    init = [] if warm else [(0xfe4dd8f0, (None, 0), 0), (0xfe3f43f8, (None, 1), 101),
                            (0xfe3f43f8, (None, 1), 102), (0xfe49670c, (), 42)]
    segment(r, 0xfe49d7b1, LOOP, [WAIT, *DISCONNECT, *CLEAN, TRACE, ALTERNATE, *START_ALT[:2],
                                  *init, (LOG, (49, 1), 0), (0xfe496ec2, (42, 1), 0),
                                  (LOG, (50, 1, None, 1), 0), *posted(r, PACKET, 2)])
    v.require(state(r) == (1, 1, 0, 2) and not r.load(RECORD+32) and slots(r) == DEFAULTS
              and r.load(ALT) == r.load(ALT+12) == 1 and r.load(PACKET) == 2,
              "alternate open from state callback")


def exercise(r):
    alternate(r)
    alternate(r, True)


if __name__ == "__main__":
    run("v122", exercise, [], "128 alternate open posts split between first and repeated initialization")
