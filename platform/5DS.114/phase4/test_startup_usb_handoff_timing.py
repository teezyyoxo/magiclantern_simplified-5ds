# SPDX-License-Identifier: GPL-2.0-or-later
"""V265. Restore the client selected by the next driver receive."""
from test_startup_usb_gate_review import DECODE, QUEUE, RECORD, SWITCH, UC_ARM_REG_LR, UC_ARM_REG_SP
from test_startup_usb_handoff_empty import (CLIENT, CURRENT, DONE, MESSAGE, NEXT, WORKER, deliver,
                                            order, until)
from test_startup_usb_priority_close import release
from test_usb_replay import run, v


def client_receive(r):
    client = deliver(r)
    until(r, NEXT+1, SWITCH)
    order(r, CLIENT)
    v.require(r.load(CURRENT) == CLIENT and r.load(QUEUE) == WORKER, "selected client")
    worker = r.cpu.context_save()
    r.cpu.context_restore(client)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODE, *release(r, MESSAGE))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 10 and r.load(MESSAGE) == 0xa5a5a5a5
              and r.load(RECORD+36) == 1 and r.load(DONE+8) == 1, "copied on client stack")
    return worker


def exercise(r):
    client_receive(r)


if __name__ == "__main__":
    run("v265", exercise, [], "64 resumed client receives of packet 10 after the driver blocked")
