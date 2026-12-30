# SPDX-License-Identifier: GPL-2.0-or-later
"""V179. Follow the transition wrapper when both active settings are odd."""
from test_startup_usb_source_deferral import BEGIN, LOG, REQUEST, select
from test_startup_usb_source_timer import conditions
from test_usb_replay import run

GUARD = 0xfe4187e4


def transition(enable, result):
    return [(GUARD, (50, 0), 0), (LOG, (66, 1, None, 2, enable), 0),
            (0xfe3d750c if enable else 0xfe3d743e, (2,), result), (GUARD, (50, 1), 0)]


def exercise(r):
    conditions(r)
    r.code.append((REQUEST, 0xfe3d764a))
    for request in (0, 1):
        for reply in (0, 1, 2):
            calls = transition(1, reply)
            if reply == 1:
                calls.append((LOG, (51, 1), 0))
            else:
                if request:
                    calls.extend(transition(0, 1))
                calls.append(BEGIN)
            select(r, 3, 3, 1, int(reply == 1), *calls, request=request)


if __name__ == "__main__":
    run("v179", exercise, [], "384 manager requests with 128 reverse transitions")
