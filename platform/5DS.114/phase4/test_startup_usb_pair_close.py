# SPDX-License-Identifier: GPL-2.0-or-later
"""V142. Compare the resources selected by close after one and two opens."""
from test_startup_usb_client_gate import TRACE
from test_startup_usb_pair_open import (BLOCK, DECODE, FIRST, FRESH, LOOP, RECORD, SECOND,
                                         TEMPLATE, enable, handles, pair, segment, supply)
from test_startup_usb_resume_sources import DEFAULTS, slots
from test_startup_usb_selector_restore import DISCONNECT, RESET, USB_STOP
from test_usb_replay import run, v

TEARDOWN = [(RESET, 0xfe310d94), (0xfe571dfa, 0xfe571e4c), (0xfe571b66, 0xfe571b84),
            (0xfe572f0c, 0xfe572f1c)]
PREP = (0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0)


def cleanup(r, obj, services, flag):
    def release(ptr):
        v.require(not r.load(ptr+80) and slots(r) == DEFAULTS, "callbacks retired")
        r.cpu.mem_write(ptr, bytes([0xa5])*84)
        return 0
    driver, one, two, three = services
    return [(0xfe49b83a, (driver,), 0), (0xfe3111ee, (driver, 1), 0),
            (0xfe326604, (three,), 0), (0xfe30627a, (two,), 0), (0xfe326f0e, (one,), 0),
            (0xfe326cce, (), 0), (0xfe3f4520, (obj,), release),
            (0xfe3f3dc0, (flag, 1), 0), (0xfe3f43e0, (flag,), 0)]


def close(r, twice):
    if twice:
        pair(r)
        obj, services, flag = FRESH, SECOND, 190
    else:
        enable(r)
        r.store(RECORD, 0)
        r.store(RECORD+44, 0)
        obj, services, flag = BLOCK, FIRST, 90
    r.code.extend(TEARDOWN)
    supply(r, 3)
    segment(r, DECODE+1, LOOP, [PREP, USB_STOP, *DISCONNECT, *cleanup(r, obj, services, flag), TRACE])
    v.require(r.load(obj+80) == 0xa5a5a5a5 and not r.load(RECORD+32)
              and not r.load(RECORD+36), "current object retired")
    if twice:
        v.require(handles(r, BLOCK) == FIRST and r.load(BLOCK+80) == r.load(TEMPLATE+80),
                  "prior object outside observed release")


def exercise(r):
    close(r, False)
    close(r, True)


if __name__ == "__main__":
    run("v142", exercise, [], "128 closes including 64 after a duplicate open")
