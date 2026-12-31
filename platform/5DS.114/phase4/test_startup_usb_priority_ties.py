# SPDX-License-Identifier: GPL-2.0-or-later
"""V205. Use the scheduler ready lists to resolve tied priorities."""
from test_dispatch import CURRENT
from test_post import KERNEL, SWITCH
from test_services import Replay
from test_startup_usb_manager_priority import kernel
from test_usb_replay import run, v

RUN, MANAGER, CLIENT, DRIVER, IDLE = (0x108000+i*512 for i in range(5))
READY, PICK, CHECK = 0x80000883, 0x8000085f, 0x80000a97


def row(priority=25):
    return RUN+8*priority


def init(r, current=MANAGER):
    kernel(r)
    r.code.extend(KERNEL)
    r.cpu.mem_write(RUN, bytes(2560))
    for offset, value in enumerate((current, 0, RUN, row(33), row(33))):
        r.store(CURRENT+offset*4, value)


def append(r, task, priority=25):
    r.store(task+8, priority)
    r.store(task+48, task)
    Replay.call(r, READY, (0, task, 0, 0), None)


def order(r, *tasks, priority=25):
    head = row(priority)
    v.require((r.load(head), r.load(head+4)) == (tasks[0], tasks[-1]), "list ends")
    for prev, task, following in zip((0, *tasks), tasks, (*tasks[1:], 0)):
        v.require((r.load(task), r.load(task+4)) == (prev, following), "list links")


def exercise(r):
    for first, second in ((CLIENT, MANAGER), (MANAGER, CLIENT)):
        for priority in (24, 25, 26):
            init(r, first)
            append(r, first)
            append(r, second, priority)
            Replay.call(r, PICK, (), second if priority < 25 else first)
            v.require(r.load(CURRENT+12) == row(min(priority, 25)), "picked row")
            if priority == 25:
                order(r, first, second)


if __name__ == "__main__":
    run("v205", exercise, [], "384 selections across both insertion orders and three priorities")
