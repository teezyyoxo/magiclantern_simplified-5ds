# SPDX-License-Identifier: GPL-2.0-or-later
"""V217. Continue the mixed client into the alternate shutdown service."""
from test_startup_usb_client_queue import ALT
from test_startup_usb_recovery_decision import ENTER, GIVE, LEAVE, TAKE
from test_startup_usb_sixth_select import DRIVER, NEW, RECORD, SHUT, mixed, segment
from test_usb_replay import run, v

UPDATE = 0xfe324212
PORT = 0xd6000000
BITS = ((4, 0xff000000), (12, 15), (256, 0xe70000),
        (264, 0xff6000), (272, 0xff6000), (280, 0xff6000))


def shutdown(r):
    mixed(r)
    r.code.append((SHUT, 0xfe3245ec))
    for offset, _ in BITS:
        r.store(PORT+offset, 0x12345678)
    v.require(r.load(ALT) == 1 and r.load(ALT+12) == 1, "alternate active")
    r.cpu.ctl_remove_cache(UPDATE, UPDATE+4)
    segment(r, SHUT+1, UPDATE, [(TAKE, (101, 0), 0), *([ENTER, LEAVE]*6)])
    v.require(all(r.load(PORT+off) == 0x12345678 | mask for off, mask in BITS)
              and not r.load(ALT) and r.load(RECORD+32) == NEW and not r.load(DRIVER+8),
              "alternate inactive before USB enable")


def exercise(r):
    shutdown(r)


if __name__ == "__main__":
    run("v217", exercise, [], "64 alternate shutdowns with six register updates before notification")
