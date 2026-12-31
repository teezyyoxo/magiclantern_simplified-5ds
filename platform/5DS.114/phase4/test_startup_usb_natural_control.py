# SPDX-License-Identifier: GPL-2.0-or-later
"""V297. Service both elapsed timers together and follow the dispatch order."""
from test_startup_usb_gate_ready import UC_ARM_REG_LR
from test_startup_usb_gate_wake import LOCK, RELEASE, SEND
from test_startup_usb_natural_finish import DONE, HEAD, MANAGER, WORKER, park, resume, state, until
from test_startup_usb_natural_release import order, sleeping
from test_startup_usb_natural_worker import service
from test_usb_replay import run, v


def elapsed(r, ms=15000):
    client, manager, worker = sleeping(r)
    service(r, ms, WORKER)
    order(r, WORKER, MANAGER)
    v.require(not r.load(HEAD) and not r.load(DONE) and not r.load(DONE+8)
              and not r.load(LOCK+8), "both timers elapsed")
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND)
    until(r, SEND+1, RELEASE)
    v.require(r.load(DONE+8) == 1, "late signal")
    waiting = park(r)
    resume(r, manager, 9)
    v.require(state(r) == (0, 0, 0, 0) and r.load(DONE+8) == 1, "timeout survives signal")
    return client, waiting


def exercise(r):
    for ms in (15000, 15001):
        elapsed(r, ms)


if __name__ == "__main__":
    run("v297", exercise, [], "128 simultaneous timer service trials at and after the setup deadline")
