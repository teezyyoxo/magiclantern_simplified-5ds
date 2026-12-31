# SPDX-License-Identifier: GPL-2.0-or-later
"""V299. Order the enable completion and deadline after a normal setup."""
from test_startup_usb_client_start import REPORT
from test_startup_usb_gate_review import REGS, SWITCH, UC_ARM_REG_LR
from test_startup_usb_natural_finish import completed
from test_startup_usb_natural_stop import (CLIENT, CURRENT, DONE, HEAD, NEXT, RECORD,
                                          WORKER, finish, until)
from test_startup_usb_natural_wake import COMPLETE, enable, scan, wake
from test_startup_usb_natural_worker import order, service
from test_usb_replay import run, v


def decide(r, first):
    client = scan(r, enable(r, completed(r)))
    if first:
        wake(r)
    worker = r.cpu.context_save()
    service(r, 10020, WORKER)
    r.cpu.context_restore(worker)
    if not first:
        until(r, COMPLETE+1, NEXT)
    order(r, WORKER, CLIENT)
    v.require(not r.load(HEAD) and not r.load(DONE) and r.load(DONE+8) == int(not first),
              "enable signal ordering")
    if first:
        finish(r, client, False)
    else:
        until(r, NEXT+1, SWITCH)
        v.require(r.load(CURRENT) == CLIENT, "client selected after expiry")
        r.cpu.context_restore(client)
        until(r, r.cpu.reg_read(UC_ARM_REG_LR), REPORT)
        v.require(r.cpu.reg_read(REGS[2]) == 0x166 and not r.load(RECORD+36)
                  and r.load(DONE+8) == 1, "enable diagnostic")


def exercise(r):
    decide(r, True)
    decide(r, False)


if __name__ == "__main__":
    run("v299", exercise, [], "128 command 22 deadline comparisons after a scheduled command 24 return")
