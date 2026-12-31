# SPDX-License-Identifier: GPL-2.0-or-later
"""V222. Trace both stops on the generated close up to the command 23 wait."""
from test_startup_usb_client_start import OUT, post
from test_startup_usb_recovery_decision import ENTER, GIVE, LEAVE, TAKE
from test_startup_usb_sixth_join import (ALT, DRIVER, NEW, RECORD, STOP_ALT, closing, segment, state)
from test_usb_replay import run, v

WAIT = 0xfe49d7b0
SUBMIT = 0xfe4dd9d4


def stop(r, result=0):
    closing(r)
    r.code.append((STOP_ALT, 0xfe324146))
    r.cpu.ctl_remove_cache(WAIT, WAIT+4)
    segment(r, STOP_ALT+1, WAIT,
            [(TAKE, (102, 0), 0), ENTER, LEAVE, (0xfe4dd394, (), 0), (0xfe4dd76a, (), 0),
             (SUBMIT, (4, 0, 4, 0, 0), result), (GIVE, (102,), 0), (0xfe3f4530, (0, 1), 0), *post(r, 23)])
    v.require(not r.load(ALT+8) and not r.load(DRIVER+8) and r.load(OUT) == 23
              and r.load(RECORD+32) == NEW and state(r) == (2, 2, 2, 0),
              "both enables down at USB stop wait")


def exercise(r):
    stop(r)


if __name__ == "__main__":
    run("v222", exercise, [], "64 alternate stops followed by USB command 23")
