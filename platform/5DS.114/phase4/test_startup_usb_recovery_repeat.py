# SPDX-License-Identifier: GPL-2.0-or-later
"""V196. Compare the status-one path and its second 15-second wait."""
from test_startup_usb_client_start import LOG
from test_startup_usb_recovery_reopen import (DEST, EXPIRED, NOTIFY, OUT, REGS, RELEASE, REPORT,
                                              SAVED, STOP, post, segment, start, state, timer)
from test_usb_replay import run, v


def exercise(r):
    start(r, 1)
    r.code.append((0xfe310ec2, 0xfe310efa))
    v.require(r.load(0xa8a4+12) == 1, "retained alternate initialization")
    segment(r, REPORT+1, 0xfe49d930, [(REPORT, (None, None, 0x20c), 0)])
    segment(r, 0xfe49d931, 0xfe49d956, [*post(r, 27), EXPIRED])
    v.require(r.cpu.reg_read(REGS[2]) == 0x216 and r.load(OUT) == 27 and not r.load(SAVED)
              and state(r) == (0, 0, 0, 0) and not r.load(DEST), "second expiry")
    segment(r, 0xfe49d957, STOP, [(REPORT, (None, None, 0x216), 0), RELEASE,
                                 (LOG, (49, 22), 0), (0xfe4c3f74, (0,), 0),
                                 (0xfe4c3fc4, (), 0),
                                 (0xfe3244e8, (), 0), NOTIFY, timer(76)])
    v.require(state(r) == (1, 1, 2, 1) and r.load(SAVED) == 76 and not r.load(DEST),
              "alternate after two supplied returns")


if __name__ == "__main__":
    run("v196", exercise, [], "64 paired expiry reports for commands 24 and 27 and 64 alternate selections")
