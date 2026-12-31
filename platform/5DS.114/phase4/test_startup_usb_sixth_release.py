# SPDX-License-Identifier: GPL-2.0-or-later
"""V225. Reopen USB after the report control and compare both driver records."""
from test_startup_usb_pair_handles import build
from test_startup_usb_sixth_event import FRESH, NEW, RECORD, USB, alternate, retired, row, state
from test_usb_replay import run, v

THIRD = NEW+256


def exercise(r):
    retired(r, expired=True)
    before = [alternate(r, kind) for kind in (1, 2)]
    v.require(before[0][1] == before[1][1] == FRESH and row(r, 2)[1] == NEW,
              "after supplied report return")
    build(r, THIRD, 200)
    v.require(r.load(RECORD+32) == THIRD and r.load(THIRD+64) == USB
              and r.load(NEW+80) == 0xa5a5a5a5 and state(r) == (2, 2, 2, 0)
              and [alternate(r, kind) for kind in (1, 2)] == before,
              "replacement USB client with alternate rows retained")


if __name__ == "__main__":
    run("v225", exercise, [], "64 supplied report returns followed by 64 replacement client opens")
