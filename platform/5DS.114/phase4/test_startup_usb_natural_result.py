# SPDX-License-Identifier: GPL-2.0-or-later
"""V292. Confirm cleanup with matched completions on the interrupt path."""
from test_startup_usb_gate_review import FRESH, state
from test_startup_usb_natural_client import (CLIENT, CURRENT, DONE, HEAD, NEXT, RECORD,
                                            SWITCH, TRACE, UC_ARM_REG_LR, stop23, until)
from test_startup_usb_natural_delay import ALTERNATE, DISCONNECT, TEARDOWN, cleanup
from test_startup_usb_natural_manager import REARM
from test_usb_replay import run, v


def retired(r):
    client = stop23(r)
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == CLIENT, "client after stop")
    r.cpu.context_restore(client)
    r.code.extend(TEARDOWN)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), ALTERNATE, (REARM, (0, 0), 0), *DISCONNECT,
          *cleanup(r, FRESH, (42, 92, 96, 94), 90), TRACE)
    v.require(not r.load(HEAD) and not r.load(DONE+8) and not r.load(RECORD+32)
              and r.load(FRESH+80) == 0xa5a5a5a5 and state(r) == (2, 0, 0, 0),
              "same retirement with no surplus")


def exercise(r):
    retired(r)


if __name__ == "__main__":
    run("v292", exercise, [], "64 on-time closes retiring the USB client with zero surplus completions")
