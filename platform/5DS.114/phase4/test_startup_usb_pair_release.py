# SPDX-License-Identifier: GPL-2.0-or-later
"""V143. Test the close helper separately from selection of the current object."""
from test_services import Replay
from test_startup_usb_pair_close import BLOCK, FIRST, FRESH, RECORD, TEARDOWN, cleanup, pair
from test_startup_usb_resume_sources import CALLBACKS, CLOSE, DEFAULTS, slots
from test_usb_replay import run, v


def exercise(r):
    for valid in (False, True):
        pair(r)
        r.code.extend(TEARDOWN)
        if not valid:
            r.store(BLOCK+80, 0)
        calls = cleanup(r, BLOCK, FIRST, 90)[:7] if valid else []
        Replay.call(r, CLOSE+1, (BLOCK,), 0 if valid else 7, *calls)
        v.require(r.load(RECORD+32) == FRESH and r.load(RECORD+92) == 190
                  and r.load(RECORD+36) == 1 and r.load(FRESH+80) != 0,
                  "client publication independent of helper")
        v.require(slots(r) == (DEFAULTS if valid else CALLBACKS), "shared callback state")


if __name__ == "__main__":
    run("v143", exercise, [], "128 explicit prior object comparisons with 64 marker refusals")
