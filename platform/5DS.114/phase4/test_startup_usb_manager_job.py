# SPDX-License-Identifier: GPL-2.0-or-later
"""V201. Follow the manager task request through the worker constructor."""
from test_startup_usb_manager_install import BASE, BUILD, DISPATCH, JOB, install, segment, state
from test_usb_replay import run, v

NAME = 0xfe7452ec
CREATE = 0xfe3f4478
PUBLISH = 0xfe416ef8
LOCK = (0xfe3f44d0, (None, 1), 94)


def build(r, pool):
    r.cpu.ctl_remove_cache(BUILD, 0xfe464474)
    install(r, pool)
    r.code.append((BUILD, 0xfe464474))
    name = r.load(NAME)
    return [(0xfe3f4510, (28,), JOB), (0xfe3f4460, (name, 1200), 86),
            (0xfe14b2c8, (1200,), 88), (CREATE, (name, 25, 0, 0xfe4643c3, JOB), 90)]


def published(r, job):
    v.require(r.load(0x5040) == BASE and r.load(BASE+4) == job and r.load(BASE+8) == DISPATCH
              and [r.load(BASE+i) for i in (12, 16, 20, 24, 28, 44)] == [0, 0, 0, 66, 25, 94]
              and state(r) == (0, 0, 0, 0), "published manager")


def exercise(r):
    for pool in (True, False):
        calls = build(r, pool)
        segment(r, BUILD+1, PUBLISH, [*calls, LOCK])
        published(r, JOB)
        v.require([r.load(JOB+i) for i in range(0, 28, 4)] ==
                  [r.load(0xfea021ac), r.load(NAME), 1, 90, 86, 88, 0xfe416dcb], "worker fields")


if __name__ == "__main__":
    run("v201", exercise, [], "128 task creations with queue, secondary handle and entry checks")
