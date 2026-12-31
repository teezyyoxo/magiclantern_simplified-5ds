# SPDX-License-Identifier: GPL-2.0-or-later
"""V275. Continue the original wait after both driver commands."""
from test_startup_usb_gate_ready import REARM, REGS, SWITCH, UC_ARM_REG_LR
from test_startup_usb_gate_review import QUEUE
from test_startup_usb_natural_timer import (CLIENT, CURRENT, DONE, HEAD, NEXT, WORKER, order,
                                            stopped, until)
from test_usb_replay import run, v

RESULT23 = 0xfe49d7b4


def resume(r, client, alarm=True):
    r.cpu.context_restore(client)
    calls = [(REARM, (0, 0), 0)] if alarm else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), RESULT23, *calls)
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(HEAD) and not r.load(HEAD+4)
              and r.load(DONE+8) == 1, "stop result and extra completion")


def park(r):
    client = stopped(r)
    until(r, NEXT+1, SWITCH)
    order(r, CLIENT)
    v.require(r.load(CURRENT) == CLIENT and r.load(QUEUE) == WORKER, "worker blocked")
    worker = r.cpu.context_save()
    resume(r, client)
    return worker


def exercise(r):
    park(r)


if __name__ == "__main__":
    run("v275", exercise, [], "64 successful stop returns with a spare token after timer cleanup")
