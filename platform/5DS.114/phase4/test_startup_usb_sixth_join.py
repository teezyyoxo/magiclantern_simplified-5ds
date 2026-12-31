# SPDX-License-Identifier: GPL-2.0-or-later
"""V221. Decode the close posted during alternate shutdown."""
from test_startup_usb_client_gate import DECODE, receive
from test_startup_usb_pair_close import PREP
from test_startup_usb_sixth_signal import ALT, CLOSE, DRIVER, NEW, RECORD, enabled, segment, state
from test_usb_replay import run, v

STOP_ALT = 0xfe3240f6


def closing(r):
    enabled(r)
    receive(r, 3, CLOSE)
    r.cpu.ctl_remove_cache(STOP_ALT, STOP_ALT+8)
    segment(r, DECODE+1, STOP_ALT, [PREP])
    v.require(r.load(RECORD+32) == NEW and r.load(ALT+8) == r.load(DRIVER+8) == 1
              and not r.load(ALT) and state(r) == (2, 2, 2, 2), "both still enabled")


def exercise(r):
    closing(r)


if __name__ == "__main__":
    run("v221", exercise, [], "64 generated closes entering alternate stop before USB stop")
