# SPDX-License-Identifier: GPL-2.0-or-later
"""V295. Resume the twenty-millisecond worker and complete the manager wait."""
from test_startup_usb_gate_ready import UC_ARM_REG_LR
from test_startup_usb_gate_wake import SEND
from test_startup_usb_natural_wait import (CLIENT, CURRENT, DONE, FLAG, HEAD, MANAGER, WORKER,
                                          open_client, park, publish, resume, signal, state, until)
from test_startup_usb_natural_worker import wake
from test_usb_replay import run, v


def completed(r, ms=20):
    client, manager, worker = wake(r, ms)
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND)
    v.require(r.load(CURRENT) == WORKER and r.load(HEAD) == MANAGER+40
              and r.load(DONE) == MANAGER, "setup waiter still present")
    signal(r)
    waiter = park(r)
    resume(r, manager)
    publish(r)
    open_client(r, client)
    v.require(r.load(CURRENT) == CLIENT and not r.load(FLAG) and state(r) == (2, 2, 2, 0),
              "scheduled sleep followed by clean open")
    return waiter


def exercise(r):
    completed(r)


if __name__ == "__main__":
    run("v295", exercise, [], "64 opens with the stock worker sleep and a live manager deadline")
