# SPDX-License-Identifier: GPL-2.0-or-later
"""V165. Deliver a repeated USB startup event against the file readiness bit."""
from test_services import Replay
from test_startup_usb_access_budget import BLOCK, POST
from test_startup_usb_boot_event import END, EVENT, LOG, OWNER, finish, state
from test_startup_usb_client_switch import INIT
from test_usb_replay import run, v

SEQ = BLOCK+3072
USB, FILE = 0x4000, 0x80
POST_STAGE = (POST, (70, 4), 0)
LOCK = (0xfe3f4440, (), 7)
UNLOCK = (0xfe3f4448, (7,), 0)
TRACE = (LOG, (0, 2), 0)
ERROR = (LOG, (0, 22), 0)


def setup(r):
    finish(r, True, 0)
    r.code.extend([(END, END+2), (EVENT, 0xfe0fd098)])
    r.store(OWNER, SEQ)
    for k, word in ((0, r.load(0xfe744388)), (4, 50), (12, 70), (24, 5), (28, 4)):
        r.store(SEQ+k, word)


def notify(bits):
    return [TRACE, (LOG, (0, 3, None, 4, bits), 0), LOCK, UNLOCK]


def exercise(r):
    setup(r)
    for bits in (USB|FILE, USB, FILE, 0):
        r.store(SEQ+32, bits)
        calls = notify(bits) if bits & USB else [TRACE, ERROR]
        if bits == USB:
            calls.append(POST_STAGE)
        Replay.call(r, INIT+1, (), 0 if bits & USB else 3, *calls)
        v.require(r.load(SEQ+32) == bits & FILE and state(r) == (0, 0, 0, 0), "file bit retained")


if __name__ == "__main__":
    run("v165", exercise, [], "256 repeated startup events at the stage four barrier")
