# SPDX-License-Identifier: GPL-2.0-or-later
"""V202. Check the manager secondary store up to the worker creation call."""
from test_startup_usb_manager_job import (BASE, BUILD, CREATE, JOB, LOCK, PUBLISH,
                                           build, published, segment)
from test_usb_replay import run, v

SECOND, ARRAY = 0x110400, 0x112000
RESERVE = 0xfe3f4510


def storage(r, pool):
    calls = build(r, pool)
    r.code.append((0xfe14b2c8, 0xfe14b2fe))
    r.cpu.mem_write(SECOND, bytes([255])*20)
    return [*calls[:2], (RESERVE, (20,), SECOND), (RESERVE, (4800,), ARRAY), calls[3]]


def exercise(r):
    for pool in (False, True):
        calls = storage(r, pool)
        r.cpu.ctl_remove_cache(CREATE, CREATE+8)
        segment(r, BUILD+1, CREATE, calls[:-1])
        v.require([r.load(SECOND+i) for i in range(0, 20, 4)] ==
                  [r.load(0xfea021a8), ARRAY, 1200, 0, 0] and r.load(JOB+20) == SECOND
                  and not r.load(0x5040) and not r.load(BASE+4), "ready before task")
        segment(r, CREATE, PUBLISH, [calls[-1], LOCK])
        published(r, JOB)


if __name__ == "__main__":
    run("v202", exercise, [], "128 manager jobs with 1200 secondary entries and two distinct allocation sizes")
