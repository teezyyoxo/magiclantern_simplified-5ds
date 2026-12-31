# SPDX-License-Identifier: GPL-2.0-or-later
"""V230. Test the caller of ready-list rotation with dispatch held."""
from test_post import HOLD, RESUME, depth
from test_startup_usb_priority_ties import CLIENT, CURRENT, MANAGER, Replay, append, init, order
from test_startup_usb_priority_window import ROTATE
from test_usb_replay import run, v

REQUEST = 0x800010f9
SELF = 0xffffffff


def pair(r):
    init(r)
    r.code.extend([(REQUEST-1, 0x80001128), (ROTATE-1, 0x80000b60)])
    r.store(0x46ac, 32)
    append(r, MANAGER)
    append(r, CLIENT)


def exercise(r):
    pair(r)
    Replay.call(r, HOLD, (), 0)
    for target in (32, 33, 0xfffffffe, 24, SELF, 25):
        Replay.call(r, REQUEST, (target,), SELF if target in (32, 33, 0xfffffffe) else 0)
        order(r, *([CLIENT, MANAGER] if target == SELF else [MANAGER, CLIENT]))
        v.require(r.load(CURRENT) == MANAGER and depth(r, MANAGER) == 1, "held rotation")
    Replay.call(r, RESUME, (), 0)
    order(r, MANAGER, CLIENT)


if __name__ == "__main__":
    run("v230", exercise, [], "384 rotation requests covering three accepted rows and three invalid inputs")
