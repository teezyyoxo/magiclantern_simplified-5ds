# SPDX-License-Identifier: GPL-2.0-or-later
"""V298. Keep the worker's scheduled wake fixed and switch only the service order."""
from test_startup_usb_gate_ready import UC_ARM_REG_LR
from test_startup_usb_gate_wake import RELEASE, SEND
from test_startup_usb_natural_finish import (DONE, HEAD, MANAGER, WORKER, park, publish,
                                            resume, signal, state, until, wake)
from test_startup_usb_natural_worker import order, service
from test_usb_replay import run, v


def exercise(r):
    for first in (True, False):
        _, manager, worker = wake(r)
        r.cpu.context_restore(worker)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND)
        if first:
            signal(r)
        active = r.cpu.context_save()
        service(r, 15000, WORKER)
        r.cpu.context_restore(active)
        if not first:
            until(r, SEND+1, RELEASE)
        order(r, WORKER, MANAGER)
        v.require(not r.load(HEAD) and r.load(DONE+8) == int(not first), "same ready order")
        park(r)
        resume(r, manager, 0 if first else 9)
        if first:
            publish(r)
        v.require(state(r) == ((2, 2, 2, 0) if first else (0, 0, 0, 0)), "publication")


if __name__ == "__main__":
    run("v298", exercise, [], "128 ordered signal and expiry pairs after the same 20 millisecond wake")
