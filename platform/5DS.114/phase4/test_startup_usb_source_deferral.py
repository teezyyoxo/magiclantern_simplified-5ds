# SPDX-License-Identifier: GPL-2.0-or-later
"""V176. Follow the low bits of each active row into the optional status check."""
from test_startup_usb_source_filter import CONFIG, LOG, PREPARE, decide, pair, prepare
from test_usb_replay import run, v

SAMPLE, REQUEST = 0xfe41e7cc, 0xfe3d7608
BEGIN = (PREPARE, (65,), 0)


def select(r, idx, a, b, result, *tail, request=0):
    pair(r, idx, a, b)
    decide(r, result, (LOG, (51, 1, None, a, b), 0), *tail, request=request)


def exercise(r):
    prepare(r)
    r.store(CONFIG+84, 0)
    for idx in (1, 2, 3):
        for a in (2, 3):
            for b in (0, 1):
                for value in (0, 1):
                    tail = []
                    if not (a & b & 1):
                        tail.append((SAMPLE, (), value))
                        if value:
                            tail.append((REQUEST, (1, 2), 0))
                    select(r, idx, a, b, 0, *tail, BEGIN)


if __name__ == "__main__":
    run("v176", exercise, [], "1536 paired row checks with 384 direct preparations")
