# SPDX-License-Identifier: GPL-2.0-or-later
"""V248. Reverse the signal and deadline while keeping the worker current."""
from test_startup_usb_client_start import REPORT
from test_startup_usb_gate_ready import (CURRENT, DONE, HEAD, MANAGER, REGS, RESULT, WORKER,
                                         order, park, ready, resume)
from test_startup_usb_gate_return import interrupt
from test_startup_usb_gate_wake import LOCK, RELEASE, SEND, segment
from test_startup_usb_gate_wait import state
from test_usb_replay import run, v


def late(r):
    client, manager = ready(r)
    interrupt(r)
    order(r, WORKER, MANAGER)
    v.require(not r.load(HEAD) and not r.load(DONE) and not r.load(DONE+8)
              and not r.load(LOCK+8), "timed out before signal")
    segment(r, SEND+1, RELEASE, [])
    order(r, WORKER, MANAGER)
    v.require(r.load(CURRENT) == WORKER and r.load(DONE+8) == 1, "late credit")
    worker = park(r)
    resume(r, manager, 9)
    r.cpu.ctl_remove_cache(REPORT, REPORT+8)
    segment(r, RESULT+1, REPORT, [])
    v.require(r.cpu.reg_read(REGS[2]) == 0x20c and state(r) == (0, 0, 0, 0)
              and r.load(DONE+8) == 1, "report before open")
    return client, worker


def exercise(r):
    late(r)


if __name__ == "__main__":
    run("v248", exercise, [], "64 expiry-first command 24 completions leaving a signal for a later wait")
