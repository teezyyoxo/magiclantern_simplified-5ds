# SPDX-License-Identifier: GPL-2.0-or-later
"""V161. Record selector and mode at each cold registration callback."""
from unicorn import UC_HOOK_CODE

from test_startup_usb_client_switch import ALT, CALLBACK, DRIVER, PACKET, TABLE, cold
from test_startup_usb_selector_store import state, watch
from test_usb_replay import run, v


def registration(r, pool):
    seen, stores = [], []
    at = CALLBACK-1
    observe = r.cpu.hook_add(UC_HOOK_CODE, lambda *_: seen.append(
        (state(r), r.load(ALT+48), r.load(DRIVER+96))), begin=at, end=at)
    writes = watch(r, stores)
    try:
        cold(r, pool)
    finally:
        r.cpu.hook_del(observe)
        r.cpu.hook_del(writes)
    zero = (0, 0, 0, 0)
    v.require(seen == [(zero, CALLBACK, 0xfe49d899), (zero, CALLBACK, CALLBACK)]
              and not stores and state(r) == zero and r.load(TABLE+16) == 1
              and [r.load(PACKET+i) for i in (0, 64)] == [3, 3], "cold callback order")


def exercise(r):
    for pool in (False, True):
        registration(r, pool)


if __name__ == "__main__":
    run("v161", exercise, [], "128 cold starts with 256 callback observations before selector publication")
