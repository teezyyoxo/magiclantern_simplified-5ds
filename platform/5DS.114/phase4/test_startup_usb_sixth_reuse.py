# SPDX-License-Identifier: GPL-2.0-or-later
"""V226. Compare reuse with the ordinary sixth open after USB selection."""
from test_startup_usb_client_gate import DECODE, supply
from test_startup_usb_pair_state import EVENT, SLEEP
from test_startup_usb_sixth_select import (FRESH, OTHER, RECORD, SHUT, alternate, row, segment,
                                           state, switch)
from test_usb_replay import run, v


def reuse(r):
    switch(r)
    r.store(RECORD+40, 1)
    before = [(row(r, i), alternate(r, i)) for i in (1, 2)]
    supply(r, 2)
    segment(r, DECODE+1, SHUT, [EVENT, SLEEP])
    v.require(r.load(RECORD+32) == FRESH and r.load(FRESH+64) == OTHER
              and [(row(r, i), alternate(r, i)) for i in (1, 2)] == before
              and state(r) == (2, 2, 2, 2), "retained client at alternate shutdown")


def exercise(r):
    reuse(r)


if __name__ == "__main__":
    run("v226", exercise, [], "64 delayed reuses across the selector transition")
