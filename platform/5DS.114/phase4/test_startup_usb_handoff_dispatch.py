# SPDX-License-Identifier: GPL-2.0-or-later
"""V259. Verify a full four-register read and acknowledgement on a quiet reply."""
from test_startup_usb_handoff_next import DONE, NEXT, REPLY, idle, sample, until
from test_startup_usb_handoff_post import HANDLE, LOG, OWNER, PIN, handle
from test_startup_usb_handoff_work import ACCESS, WRITE
from test_usb_replay import run, v

SELECT = 0xfe49d1b0


def read(r, kind=2, high=0, low=0, last=0, polls=(REPLY,)):
    handle(r, True)
    until(r, HANDLE+1, SELECT, (LOG, (49, 1), 0), (OWNER, (), PIN),
          *(sample(24, item) for item in polls),
          *(sample(i, word) for i, word in enumerate((kind, high, low, last), 25)),
          (ACCESS, (WRITE, 24, REPLY), 0))
    v.require(r.load(DONE+8) == 1, "acknowledged with completion retained")


def exercise(r):
    read(r)
    until(r, SELECT+1, NEXT, sample(29, 0))
    idle(r)


if __name__ == "__main__":
    run("v259", exercise, [], "64 command 21 replies acknowledged after an active input and a matching poll")
