# SPDX-License-Identifier: GPL-2.0-or-later
"""V258. Keep the reply flag but drop the active pin before the worker check."""
from test_startup_usb_gate_wake import PIN
from test_startup_usb_handoff_callback import LOG
from test_startup_usb_handoff_next import (DONE, NEXT, RECHECK, REPLY, finish, idle, notice,
                                           sample, until)
from test_usb_replay import run, v

OWNER, HANDLE, ERROR = 0xfe310cac, 0xfe49d116, 0xfe3f3e0c


def handle(r, active):
    finish(r, REPLY)
    notice(r)
    r.code.append((HANDLE, 0xfe49d236))
    r.store(PIN, int(active) << 16)
    until(r, RECHECK+1, HANDLE, sample(24, REPLY))


def exercise(r):
    handle(r, False)
    until(r, HANDLE+1, NEXT, (LOG, (49, 1), 0), (OWNER, (), PIN), (ERROR, (49, 3), 0),
          sample(29, 0))
    v.require(r.load(DONE+8) == 1, "inactive pin")
    idle(r)


if __name__ == "__main__":
    run("v258", exercise, [], "64 queued replies with the controller inactive on the second check")
