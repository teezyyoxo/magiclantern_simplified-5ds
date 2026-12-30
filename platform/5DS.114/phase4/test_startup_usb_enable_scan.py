# SPDX-License-Identifier: GPL-2.0-or-later
"""V117. Carry the actual enable packet through the command 22 worker."""
from test_startup_usb_client_start import DRIVER, LOG, OUT, PUBLISH, configure, post, segment
from test_startup_usb_driver_cycle import dispatch
from test_startup_usb_flag_timing import ACCESS, INIT, ISR, READ, REPLY, SCAN, WRITE
from test_startup_usb_dispatch import GIVE
from test_usb_replay import run, v

TRACE = (LOG, (0, 1), 0)
COMPLETE = (GIVE, (71,), 0)
ARM = 0xfe3f4378


def pending(r):
    configure(r)
    for page in (0xd2050000, 0xd4013000):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(0xfe49d34a, 0xfe49d5a2), (0xfe49ce90, 0xfe49cebc),
                   (INIT, 0xfe49ddf0), (SCAN, 0xfe49de54)])
    r.store(0xd2050040, 0x812)
    r.store(DRIVER+48, OUT+512)
    segment(r, PUBLISH+1, 0xfe49d766, [TRACE, *post(r, 22)])
    v.require(r.load(DRIVER+8) == 1, "active before wait")


def scan(early, late, arm=0):
    enter, leave = (0xfe3f4440, (), 0), (0xfe3f4448, (), 0)
    calls = [(0xfe52a4cc, (49,), 0), enter, leave, (ACCESS, (WRITE, 10, 8), 0),
             (ACCESS, (WRITE, 8, 0x2001), 0), enter, leave]
    for i in range(31):
        calls.extend([(ACCESS, (READ, i, 0), early if i == 24 else 0), TRACE])
    calls.append((ACCESS, (READ, 24, 0), late))
    return calls, [TRACE, (ARM, (None, 170, ISR+1, 0), arm), COMPLETE]


def exercise(r):
    for early in (0, REPLY):
        for arm in (0, 1):
            pending(r)
            before, after = scan(early, 0, arm)
            dispatch(r, 22, before+after)
            v.require([r.load(a) for a in (0xd2050040, 0xd4013028, DRIVER+28)] == [18, 60, 7],
                      "configuration and unchanged status")


if __name__ == "__main__":
    run("v117", exercise, [], "256 command 22 scans with 128 nonzero registration returns")
