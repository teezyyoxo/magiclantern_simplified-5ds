# SPDX-License-Identifier: GPL-2.0-or-later
"""V277. Follow the actual close target into the initialized alternate driver."""
from test_startup_usb_client_queue import ALT
from test_startup_usb_gate_review import LOG
from test_startup_usb_natural_delay import ALTERNATE, DONE, RECORD, retire, state, until
from test_usb_replay import run, v

NOTIFY = 0xfe324212


def select(r):
    worker = retire(r)
    v.require(not r.load(ALT) and r.load(ALT+12) == 1, "initialized alternate")
    r.code.extend([(ALTERNATE, 0xfe310efa), (0xfe323e6c, 0xfe323e7c), (0xfe3244e8, 0xfe32450c)])
    until(r, ALTERNATE+1, NOTIFY, (LOG, (49, 22), 0), (0xfe4c3f74, (0,), 0),
          (0xfe4c3fc4, (), 0), (LOG, (49, 1), 0))
    v.require(r.load(ALT) == 1 and state(r) == (1, 1, 0, 0) and not r.load(RECORD+32)
              and r.load(DONE+8) == 1, "selector before notification")
    return worker


def exercise(r):
    select(r)


if __name__ == "__main__":
    run("v277", exercise, [], "64 transitions to selector 1 before the alternate notification")
