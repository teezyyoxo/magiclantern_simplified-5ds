# SPDX-License-Identifier: GPL-2.0-or-later
"""V285. Follow the quiet command 22 give into the client loop."""
from test_startup_usb_gate_ready import REARM, SWITCH, UC_ARM_REG_LR
from test_startup_usb_gate_review import FRESH, LOOP, state
from test_startup_usb_natural_wake import (CLIENT, CURRENT, DONE, HEAD, NEXT, QUEUE, RECORD,
                                          WORKER, direct, until)
from test_usb_replay import run, v


def finish(r, client, alarm=True):
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == CLIENT and r.load(QUEUE) == WORKER, "worker waiting")
    worker = r.cpu.context_save()
    r.cpu.context_restore(client)
    calls = [(REARM, (0, 0), 0)] if alarm else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), LOOP, *calls)
    v.require(not r.load(DONE+8) and not r.load(HEAD) and r.load(RECORD+36) == 1
              and r.load(RECORD+32) == FRESH and state(r) == (2, 2, 2, 0), "enabled")
    return worker


def exercise(r):
    finish(r, direct(r))


if __name__ == "__main__":
    run("v285", exercise, [], "64 normal enable returns with no signal left after the worker blocked")
