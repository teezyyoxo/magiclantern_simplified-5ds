# SPDX-License-Identifier: GPL-2.0-or-later
"""V181. Carry the manager decision through the real selector and timer caller."""
from test_startup_usb_boot_fields import registration
from test_startup_usb_selector_choice import NOTE
from test_startup_usb_selector_store import seed, watch
from test_startup_usb_source_action import ACTIVE, BLOCK, SETTINGS
from test_startup_usb_source_filter import LOG, decide
from test_startup_usb_source_state import (CHOOSE, DRIVER, EARLY, INFO, NOTIFY, PREFIX,
                                          SAVED, manager, state, timer)
from test_usb_replay import run, v

ROW, CONFIG = BLOCK+3200, BLOCK+3584
CLAIM = (0xfe3f44e0, (70, 180000), 0)
RELEASE = (0xfe3f4480, (70,), 0)
DECISION = (LOG, (51, 1, None, 1, 1), 0)


def ready(r):
    manager(r)
    code = r.code.copy()
    registration(r, True)
    r.code.extend([*code, (CHOOSE, 0xfe310f3c), (0xfe3dd880, 0xfe3dd88e),
                   (0xfe49d8e4, 0xfe49d98c), (0xfe49dcc8, 0xfe49dcce)])
    # Keep the settings outside the packet, command and simulated pool storage.
    r.store(ACTIVE, ROW)
    r.store(SETTINGS, CONFIG)
    r.cpu.mem_write(ROW, bytes(160))
    r.cpu.mem_write(CONFIG, bytes(128))
    for offset in (132, 52, 40):
        r.store(ROW+offset, 1)
    r.store(DRIVER+28, 2)
    r.store(0x5bac, 0)
    r.store(SAVED, 0)


def exercise(r):
    ready(r)
    for mode in (2, 3, 4):
        for setting in (0, 1):
            seed(r, (0, 0, 0, 0))
            r.store(CONFIG+84, setting)
            r.store(CONFIG+116, mode)
            r.store(DRIVER, 1)
            r.store(SAVED, 0)
            r.store(0x5bac, 0)
            calls = [DECISION, *PREFIX]
            if mode == 3:
                calls.append(EARLY)
            else:
                calls.extend([INFO, CLAIM, RELEASE, NOTE, NOTIFY, timer(72)])
            writes = []
            hook = watch(r, writes)
            try:
                decide(r, 0, *calls)
            finally:
                r.cpu.hook_del(hook)
            v.require([pc for pc, off, _, _ in writes if not off] == ([] if mode == 3 else [0xfe310f1a])
                      and state(r) == ((0, 0, 0, 0) if mode == 3 else (2, 2, 2, 0))
                      and r.load(SAVED) == (0 if mode == 3 else 72)
                      and r.load(0x5bac) == int(mode != 3), "retained status path")


if __name__ == "__main__":
    run("v181", exercise, [], "384 manager decisions including 128 skips and 256 USB publications")
