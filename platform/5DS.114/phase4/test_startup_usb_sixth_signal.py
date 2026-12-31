# SPDX-License-Identifier: GPL-2.0-or-later
"""V220. Observe the close across USB enable on both submission paths."""
from test_startup_usb_client_gate import LOOP
from test_startup_usb_client_start import OUT, WAIT, post
from test_startup_usb_pair_handles import INFO
from test_startup_usb_sixth_enable import (ALT, CLOSE, DRIVER, ENABLE, NEW, RECORD, notify, segment)
from test_startup_usb_sixth_select import state
from test_usb_replay import run, v


def enabled(r, result=0):
    r.cpu.ctl_remove_cache(0xfe324536, 0xfe3245ec)
    notify(r, result)
    segment(r, ENABLE+1, LOOP, [INFO, *post(r, 22), WAIT])
    v.require(r.load(OUT) == 22 and r.load(CLOSE) == 3 and r.load(RECORD+32) == NEW
              and r.load(DRIVER+8) == r.load(RECORD+36) == 1 and not r.load(ALT)
              and state(r) == (2, 2, 2, 2), "pending close after enable")


def exercise(r):
    enabled(r)
    enabled(r, 9)


if __name__ == "__main__":
    run("v220", exercise, [], "128 close notifications surviving the USB command 22 wait")
