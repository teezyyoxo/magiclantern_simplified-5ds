# SPDX-License-Identifier: GPL-2.0-or-later
"""V147. Include the USB stop worker in single and duplicate close sequences."""
from test_startup_usb_client_close import STOP, WAIT, dispatch, post
from test_startup_usb_client_start import OUT
from test_startup_usb_pair_handles import DRIVER, TABLE
from test_startup_usb_pair_unregister import (BLOCK, DECODE, DISCONNECT, EMPTY, FRESH, INFO, LOOP,
                                               PREP, RECORD, TEARDOWN, TRACE, USB, build, cleanup,
                                               prepare_usb, row, segment, supply)
from test_usb_replay import run, v


def stop(r, duplicate):
    prepare_usb(r)
    build(r, BLOCK)
    if duplicate:
        build(r, FRESH, 100)
    obj, delta = (FRESH, 100) if duplicate else (BLOCK, 0)
    services = (USB, 92+delta, 96+delta, 94+delta)
    before = [row(r, i) for i in (1, 2)]
    r.code.extend([*TEARDOWN, (0xfe49b8e4, 0xfe49b936), (0xfe49d782, 0xfe49d7cc),
                   (0xfe49df0c, 0xfe49df12), (0xfe49d34a, 0xfe49d5a2), (0xfe49ce90, 0xfe49cebc)])
    r.store(DRIVER+48, OUT+512)
    supply(r, 3)
    segment(r, DECODE+1, 0xfe49d7b0, [PREP, INFO, *post(r, 23)])
    dispatch(r, 23, STOP)
    v.require(not r.load(DRIVER+8) and r.load(RECORD+32) == obj
              and [row(r, i) for i in (1, 2)] == before, "stop before cleanup")
    segment(r, 0xfe49d7b1, LOOP, [WAIT, *DISCONNECT, INFO,
                                *cleanup(r, obj, services, 90+delta)[2:], TRACE])
    v.require(r.load(TABLE) == 2 and not r.load(TABLE+4) and not r.load(TABLE+8)
              and row(r, 1) == EMPTY and row(r, 2) == before[1] and not r.load(RECORD+32),
              "ordinary close after stop")


def exercise(r):
    stop(r, False)
    stop(r, True)


if __name__ == "__main__":
    run("v147", exercise, [], "128 command 23 worker returns followed by ordinary client cleanup")
