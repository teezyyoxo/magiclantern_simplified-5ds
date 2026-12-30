# SPDX-License-Identifier: GPL-2.0-or-later
"""V102. Follow message 2 through object publication and callback installation."""
from test_startup_usb_client_gate import (BLOCK, DECODE, LOOP, OWNER, RECORD, TEMPLATE, TRACE,
                                          copy, prepare, segment, supply)
from test_startup_usb_resume_sources import CALLBACKS, DRIVER, OPEN, TABLE, slots
from test_usb_replay import run, v

ENABLE = 0xfe310d0c
PUBLISH = 0xfe57237a


def opening(r):
    prepare(r)
    r.code.extend([(OPEN, 0xfe5722a6), (0xfe310d94, 0xfe310dc8), (0xfe310dfc, 0xfe310e30),
                   (0xfe49d7cc, 0xfe49d7fe), (0xfe49d83a, 0xfe49d86c),
                   (0xfe310fe8, 0xfe311000), (0xfe49d67a, 0xfe49d680),
                   (0xfe31117e, 0xfe3111ee)])
    r.store(TABLE, 2)
    r.store(DRIVER+60, 42)
    supply(r, 2)
    calls = [(0xfe3f43d8, (None, 0), 90), (0xfe3f43c8, (90, 1), 0),
             (0xfe3f4508, (84,), BLOCK), (0xfe3f44e8, (BLOCK, TEMPLATE, 84), copy(r)),
             *((0xfe49b862, (42, n, 0xfe5720e3, BLOCK+40, BLOCK), 0) for n in (1, 2)),
             (0xfe49b7f6, (42, 0xfe5720c1, 0), 0), (0xfe326e3c, (), 92),
             (0xfe326c98, (), 0), (0xfe326568, (1,), 94), (0xfe306238, (92,), 96),
             (0xfe326fce, (92, 0xfe5720a3, 0), 0), (0xfe2e4272, (OWNER-16, 0), 0), TRACE]
    segment(r, DECODE+1, PUBLISH, calls)
    v.require(slots(r) == CALLBACKS and r.load(RECORD+32) == r.load(OWNER-16) == BLOCK
              and r.load(BLOCK+80) == r.load(TEMPLATE+80) != 0, "object published")
    v.require([r.load(BLOCK+i) for i in (64, 68, 72, 76)] == [42, 92, 96, 94]
              and not r.load(RECORD+36), "services ready before enable")


def exercise(r):
    for number, target in ((10, 0xfe57289e), (11, 0xfe5728c2)):
        opening(r)
        segment(r, PUBLISH+1, LOOP, [(ENABLE, (), 0)])
        v.require(r.load(RECORD+36) == 1, "client enabled")
        supply(r, number)
        segment(r, DECODE+1, target, [])


if __name__ == "__main__":
    run("v102", exercise, [], "128 message 2 opens and 128 accepted client messages")
