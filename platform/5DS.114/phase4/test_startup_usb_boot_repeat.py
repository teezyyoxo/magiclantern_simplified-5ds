# SPDX-License-Identifier: GPL-2.0-or-later
"""V163. Re-enter the startup initializer after event publication."""
from test_services import Replay
from test_startup_usb_boot_event import END, EVENT, OWNER, finish, state, watch
from test_startup_usb_client_switch import ALT, CALLBACK, DRIVER, INIT, TABLE
from test_startup_usb_selector_store import SET_MODE
from test_usb_replay import run, v


def exercise(r):
    for error in (0, 5):
        finish(r, True, error)
        r.code.extend([(END, END+2), (SET_MODE, SET_MODE+6)])
        for selector in (0, 1, 2):
            Replay.call(r, SET_MODE+1, (selector,), None)
            r.store(ALT, 1)
            r.store(DRIVER, 1)
            changes = []
            hook = watch(r, changes)
            try:
                Replay.call(r, INIT+1, (), 0, (EVENT, (r.load(OWNER), 0x4000), 0))
            finally:
                r.cpu.hook_del(hook)
            v.require(not changes and state(r) == (selector, 0, 0, 0)
                      and r.load(TABLE+16) == 1 and r.load(ALT+48) == r.load(DRIVER+96) == CALLBACK,
                      "no second registration or state dispatch")


if __name__ == "__main__":
    run("v163", exercise, [], "384 repeated startup events across three retained selector states")
