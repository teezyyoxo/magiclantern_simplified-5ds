# SPDX-License-Identifier: GPL-2.0-or-later
"""V276. Follow the successful stop up to the alternate selector."""
from test_startup_usb_gate_review import FRESH, RECORD, TRACE, state
from test_startup_usb_natural_manager import DONE, RESULT23, park, until
from test_startup_usb_pair_close import DISCONNECT, TEARDOWN, cleanup
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_usb_replay import run, v

ALTERNATE = 0xfe310ec2


def retire(r):
    worker = park(r)
    r.code.extend(TEARDOWN)
    until(r, RESULT23+1, ALTERNATE, *DISCONNECT, *cleanup(r, FRESH, (42, 92, 96, 94), 90), TRACE)
    v.require(state(r) == (2, 0, 0, 0) and not r.load(RECORD+32) and r.load(RECORD+48) == 1
              and r.load(FRESH+80) == 0xa5a5a5a5 and slots(r) == DEFAULTS
              and r.load(DONE+8) == 1, "retired with stop credit")
    return worker


def exercise(r):
    retire(r)


if __name__ == "__main__":
    run("v276", exercise, [], "64 USB client releases before alternate selection with one token retained")
