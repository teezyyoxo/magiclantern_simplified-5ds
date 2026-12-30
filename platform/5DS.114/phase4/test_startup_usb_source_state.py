# SPDX-License-Identifier: GPL-2.0-or-later
"""V180. Distinguish an early preparation return from a completed choice."""
from test_services import Replay
from test_startup_usb_selector_choice import CHOOSE, DRIVER
from test_startup_usb_source_action import CONFIG, INFO, PREPARE, prepare, state
from test_startup_usb_source_route import GUARD
from test_usb_replay import run, v

TIMER, SAVED = 0xfe46d90c, 0x9e7c
PREFIX = [INFO, (GUARD, (51, 0), 0)]
EARLY = (0xfe3f3e0c, (51, 1), 0)
NOTIFY = (0xfe2d503e, (1, 32), 0)


def manager(r):
    prepare(r)
    r.code.extend([(PREPARE, 0xfe2db110), (0xfe31162a, 0xfe31162e),
                   (0xfe49dd5c, 0xfe49dd62)])


def timer(result):
    return (TIMER, (15000, 0xfe2db08f, 0xfe2db08f, 0), result)


def exercise(r):
    manager(r)
    before = state(r)
    for setting in (0xffffffff, 0):
        for mode in (2, 3, 4):
            r.store(DRIVER+56, 0)
            r.store(SAVED, 99)
            r.store(CONFIG+84, setting)
            r.store(CONFIG+116, mode)
            calls = list(PREFIX)
            if mode == 3:
                calls.append(EARLY)
            else:
                if not setting:
                    calls.append(INFO)
                calls.append((CHOOSE, (), 0))
                if not setting:
                    calls.append(NOTIFY)
                calls.append(timer(70))
            Replay.call(r, PREPARE+1, (65,), None, *calls)
            v.require(r.load(SAVED) == (99 if mode == 3 else 70)
                      and r.load(DRIVER+56) == int(mode != 3) and state(r) == before, "timer path")


if __name__ == "__main__":
    run("v180", exercise, [], "384 preparation calls with 256 timer registrations and 128 early exits")
