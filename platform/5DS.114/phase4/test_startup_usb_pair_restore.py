# SPDX-License-Identifier: GPL-2.0-or-later
"""V148. Rebuild the USB client after the ordinary stop has completed."""
from test_startup_usb_client_start import OUT
from test_startup_usb_pair_event import (BLOCK, DRIVER, FRESH, RECORD, TABLE, USB, build, row, stop)
from test_startup_usb_resume_sources import CALLBACKS, slots
from test_usb_replay import run, v

NEW = BLOCK+2048


def reopen(r, duplicate):
    stop(r, duplicate)
    r.store(OUT, 0)
    before = row(r, 2)
    build(r, NEW, 200)
    v.require(r.load(OUT) == 22 and r.load(DRIVER+8) == r.load(RECORD+36) == 1
              and r.load(TABLE) == r.load(TABLE+4) == r.load(TABLE+8) == 2
              and row(r, 2) != before and slots(r) == CALLBACKS and r.load(USB+4) == 0xfe5720c1
              and r.load(RECORD+92) == 290, "fresh registration after stop")
    v.require(r.load((FRESH if duplicate else BLOCK)+80) == 0xa5a5a5a5, "released storage unchanged")


def exercise(r):
    reopen(r, False)
    reopen(r, True)


if __name__ == "__main__":
    run("v148", exercise, [], "128 fresh registrations and 128 new command 22 posts after stop")
