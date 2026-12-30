# SPDX-License-Identifier: GPL-2.0-or-later
"""V192. Observe the alternate registrations at the client release boundary."""
from test_services import Replay
from test_startup_usb_client_reopen import CLEAN
from test_startup_usb_recovery_decision import (DEFAULT, DRIVER, FRESH, RECORD, attach, row, state)
from test_usb_replay import run, v

RETIRE = 0xfe571dfa
EMPTY = (0xfe496fd1, 0, 0x32eec)


def retire(r):
    attach(r)
    r.code.extend([(0xfe3111ee, 0xfe311210), (0xfe496fd2, 0xfe497028)])
    earlier = row(r, 2)

    def release(ptr):
        v.require(not r.load(ptr+80) and r.load(DRIVER+4) == DEFAULT
                  and not r.load(DRIVER+8) and row(r, 1) == EMPTY
                  and row(r, 2) == earlier, "alternate registration at release")
        return 0

    Replay.call(r, RETIRE+1, (FRESH,), 0, *CLEAN[2:6], (0xfe3f4520, (FRESH,), release))
    v.require(r.load(RECORD+32) == FRESH and state(r) == (1, 1, 0, 2)
              and row(r, 1) == EMPTY and row(r, 2) == earlier, "helper return")


def exercise(r):
    retire(r)


if __name__ == "__main__":
    run("v192", exercise, [], "64 alternate client retirements with independent checks of both rows")
