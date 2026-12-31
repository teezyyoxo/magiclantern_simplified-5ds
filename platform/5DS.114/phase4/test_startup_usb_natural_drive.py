# SPDX-License-Identifier: GPL-2.0-or-later
"""V289. Carry the interrupt-originated packet to a real blocking command 27."""
from test_startup_usb_gate_review import CLIENT, DECODE, DONE, HEAD, Q, REGS, SWITCH, post
from test_startup_usb_handoff_decode import DECODED
from test_startup_usb_handoff_expiry import REQUEST, state
from test_startup_usb_handoff_timing import release
from test_startup_usb_natural_exit import OUT, PROGRAM, origin, stamp
from test_startup_usb_natural_retry import (CURRENT, LOG, MESSAGE, NEXT, UC_ARM_REG_LR,
                                           WORKER, late, order, until)
from test_usb_replay import run, v


def pending27(r):
    client = late(r)
    until(r, NEXT+1, SWITCH)
    worker = r.cpu.context_save()
    r.cpu.context_restore(client)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODE, *release(r, MESSAGE))
    r.code.extend([(0xfe57289e, 0xfe5728c2), (0xfe310cde, 0xfe310d0c), (REQUEST, 0xfe49dd32)])
    until(r, DECODE+1, SWITCH, (LOG, (50, 3), 0), post(r, 27)[0],
          origin(r, 30), (PROGRAM, stamp(10030), 0))
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(DONE) == CLIENT and r.load(HEAD) == CLIENT+40
              and r.load(Q+16) == 16 and state(r) == (2, 2, 2, 0), "27 blocks before close")
    waiting = r.cpu.context_save()
    r.cpu.context_restore(worker)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODED)
    v.require(r.cpu.reg_read(REGS[0]) == OUT and r.load(OUT) == 27, "delivered command 27")
    return waiting


def exercise(r):
    pending27(r)


if __name__ == "__main__":
    run("v289", exercise, [], "64 command 27 waits after a later interrupt with no preexisting token")
