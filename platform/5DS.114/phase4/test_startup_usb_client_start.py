# SPDX-License-Identifier: GPL-2.0-or-later
"""V103. Test the earlier client enable wait on the setup handle."""
from test_startup_usb_access_budget import LOG, POST, REPORT, TAKE
from test_startup_usb_client_open import (BLOCK, DRIVER, ENABLE, LOOP, PUBLISH, RECORD, TABLE,
                                          opening, segment)
from test_usb_replay import run, v

OUT = BLOCK+512
WAIT = (TAKE, (71, 10000), 0)
BUILDER = [(0xfe49d088, 0xfe49d0c4), (0xfe49cebc, 0xfe49cf16)]


def post(r, number):
    def check(queue, ptr):
        v.require([r.load(ptr+i) for i in (0, 4, 8)] == [number, 0, 0], "driver command")
        return 0
    return [(0xfe3f4508, (12,), OUT), (POST, (72, OUT), check)]


def configure(r):
    opening(r)
    r.code.extend([*BUILDER, (ENABLE, 0xfe310d4e), (0xfe49d738, 0xfe49d782)])
    for offset, word in ((8, 0), (20, 71), (24, 72), (44, 0), (68, 0)):
        r.store(DRIVER+offset, word)
    r.store(TABLE+8, 0)
    r.store(TABLE+12, 0)


def enable(r, active=False, timeout=False):
    configure(r)
    r.store(DRIVER+8, int(active))
    calls = [(LOG, (0, 1), 0)]
    if not active:
        calls.extend([*post(r, 22), (TAKE, (71, 10000), 9 if timeout else 0)])
    if timeout:
        segment(r, PUBLISH+1, REPORT, calls)
        v.require(not r.load(RECORD+36) and not r.load(TABLE+8), "reported before enable")
    else:
        segment(r, PUBLISH+1, LOOP, calls)
        v.require(r.load(TABLE+8) == r.load(TABLE+4) == 2 and r.load(RECORD+36) == 1,
                  "enabled")
    v.require(r.load(DRIVER+8) == 1 and r.load(DRIVER+20) == 71, "same driver handle")


def exercise(r):
    enable(r)
    enable(r, active=True)
    enable(r, timeout=True)


if __name__ == "__main__":
    run("v103", exercise, [], "128 command 22 posts, 64 skips and 64 timeout reports")
