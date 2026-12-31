# SPDX-License-Identifier: GPL-2.0-or-later
"""V286. Check the actual first callback while the newly woken client is still ready."""
from test_startup_usb_handoff_next import RECHECK, REPLY, sample
from test_startup_usb_handoff_post import HANDLE, LOG, OWNER, PIN
from test_startup_usb_handoff_reply import CALLBACK, Q
from test_startup_usb_handoff_work import ACCESS, WRITE
from test_startup_usb_natural_repeat import FIRST, FREE
from test_startup_usb_natural_stop import (CURRENT, DONE, NEXT, RECORD, WORKER,
                                          direct, finish, until)
from test_usb_replay import run, v


def reply(r):
    client = direct(r, True)
    r.code.extend([(HANDLE, 0xfe49d236), (CALLBACK, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4),
                   (0xfe31161e, 0xfe311624)])
    r.store(PIN, 0x10000)
    r.store(RECORD+60, 0)
    until(r, NEXT+1, RECHECK, (FREE, (FIRST,), 0))
    until(r, RECHECK+1, CALLBACK, sample(24, REPLY), (LOG, (49, 1), 0), (OWNER, (), PIN),
          sample(24, REPLY), sample(25, 1), sample(26, 0), sample(27, 0), sample(28, 0),
          (ACCESS, (WRITE, 24, REPLY), 0))
    v.require(r.load(CURRENT) == WORKER and not r.load(RECORD+36), "before enable")
    return client


def exercise(r):
    client = reply(r)
    until(r, CALLBACK+1, NEXT, (LOG, (50, 3), 0), sample(29, 0))
    v.require(not r.load(RECORD+60) and r.load(Q+16) == 16 and not r.load(DONE+8),
              "callback before client return")
    finish(r, client)


if __name__ == "__main__":
    run("v286", exercise, [], "64 kind 1 replies dispatched before enable publication with no packet 10")
