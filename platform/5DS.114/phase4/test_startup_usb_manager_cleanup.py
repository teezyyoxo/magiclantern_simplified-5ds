# SPDX-License-Identifier: GPL-2.0-or-later
"""V203. Compare the five worker construction exits and the manager slot."""
from test_startup_usb_manager_start import (ARRAY, BUILD, JOB, LOCK, PUBLISH, SECOND, published,
                                            segment, storage)
from test_usb_replay import run, v

FREE = 0xfe3f4520
REMOVE = (0xfe3f4468, (86,), 0)


def exercise(r):
    for step, value, cleanup in (
        (0, 0, []),
        (1, 5, [JOB]),
        (2, 0, [REMOVE, JOB]),
        (3, 0, [SECOND, REMOVE, JOB]),
        (4, 5, [ARRAY, SECOND, REMOVE, JOB]),
    ):
        calls = storage(r, True)
        r.code.append((0xfe14b2fe, 0xfe14b320))
        pc, args, _ = calls[step]
        release = [p if p == REMOVE else (FREE, (p,), 0) for p in cleanup]
        segment(r, BUILD+1, PUBLISH, [*calls[:step], (pc, args, value), *release, LOCK])
        published(r, 5)


if __name__ == "__main__":
    run("v203", exercise, [], "320 constructor error paths with ordered resource release checks")
