# SPDX-License-Identifier: GPL-2.0-or-later
"""V278. Execute the alternate callback and the client post before progress 2."""
from test_startup_usb_client_queue import CALLBACK, LOOP, posted
from test_startup_usb_gate_review import LOG, Q
from test_startup_usb_natural_pick import ALT, DONE, NOTIFY, RECORD, select, state, until
from test_usb_replay import run, v

OPEN = 0x3856c0


def notify(r):
    worker = select(r)
    r.code.extend([(NOTIFY, 0xfe324248), (0xfe5728f6, 0xfe5728fa)])
    v.require(r.load(ALT+48) == CALLBACK, "registered client callback")
    calls = posted(r, OPEN, 2)
    until(r, NOTIFY+1, 0xfe310ef4, (0xfe496ec2, (64, 1), 0), (LOG, (50, 1, None, 1), 0),
          *calls[:3], calls[-1])
    v.require(r.load(OPEN) == 2 and r.load(Q+16) == 0x10010 and state(r) == (1, 1, 0, 0),
              "alternate open queued before progress")
    until(r, 0xfe310ef5, LOOP)
    v.require(state(r) == (1, 1, 0, 2) and not r.load(RECORD+32) and r.load(DONE+8) == 1,
              "progress before next receive")
    return worker


def exercise(r):
    notify(r)


if __name__ == "__main__":
    run("v278", exercise, [], "64 alternate notifications producing an open on the original client ring")
