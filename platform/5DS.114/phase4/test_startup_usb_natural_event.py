# SPDX-License-Identifier: GPL-2.0-or-later
"""V279. Verify the next open on the original client stack."""
from test_startup_usb_gate_review import DECODE, FRESH, TRACE, UC_ARM_REG_SP, WORKER, QUEUE
from test_startup_usb_natural_callback import ALT, DONE, LOOP, OPEN, Q, RECORD, notify, until
from test_startup_usb_priority_close import release
from test_usb_replay import run, v


def opened(r):
    worker = notify(r)
    until(r, LOOP+1, DECODE, TRACE, *release(r, OPEN))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 2 and r.load(Q+16) == 16
              and r.load(QUEUE) == WORKER and r.load(FRESH+80) == 0xa5a5a5a5
              and not r.load(RECORD+32) and r.load(DONE+8) == 1 and r.load(ALT+24) == 64,
              "open follows retirement")
    return worker


def exercise(r):
    opened(r)


if __name__ == "__main__":
    run("v279", exercise, [], "64 open messages received after USB retirement and alternate selection")
