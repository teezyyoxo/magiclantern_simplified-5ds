# SPDX-License-Identifier: GPL-2.0-or-later
"""V146. Trace the driver table writes made by ordinary client close."""
from test_startup_usb_pair_close import (DISCONNECT, PREP, TEARDOWN, TRACE, USB_STOP, cleanup)
from test_startup_usb_pair_handles import (BLOCK, DECODE, FRESH, INFO, LOOP, RECORD, USB, build,
                                           prepare_usb, row, segment, supply)
from test_usb_replay import run, v

EMPTY = (0xfe49b8e3, 0, 0x32f20)


def retire(r, duplicate):
    prepare_usb(r)
    build(r, BLOCK)
    if duplicate:
        build(r, FRESH, 100)
    obj, delta = (FRESH, 100) if duplicate else (BLOCK, 0)
    retained = row(r, 2)
    r.code.extend([*TEARDOWN, (0xfe49b8e4, 0xfe49b936)])
    supply(r, 3)
    services = (USB, 92+delta, 96+delta, 94+delta)
    segment(r, DECODE+1, LOOP, [PREP, USB_STOP, *DISCONNECT, INFO,
                                *cleanup(r, obj, services, 90+delta)[2:], TRACE])
    v.require(r.load(USB+4) == 0xfe49b839 and not r.load(USB+8) and row(r, 1) == EMPTY
              and row(r, 2) == retained and not r.load(RECORD+32), "close table changes")


def exercise(r):
    retire(r, False)
    retire(r, True)


if __name__ == "__main__":
    run("v146", exercise, [], "128 closes with separate checks of both registered rows")
