# SPDX-License-Identifier: GPL-2.0-or-later
"""V244. Let the dispatch loop receive 24 and signal the waiting manager."""
from test_startup_usb_dispatch import FREE, GIVE
from test_startup_usb_gate_queue import (CLIENT, CURRENT, DONE, DRIVER, HEAD, LOCK, MANAGER,
                                         OUT, Q, QUEUE, RING, WORKER, order, queue, segment)
from test_startup_usb_gate_timer import STACK, UC_ARM_REG_SP
from test_startup_usb_tick_slice import SLEEP
from test_usb_replay import run, v

RELEASE = 0xfe49d57a
SEND = 0xfe49ce86
PIN = 0xd20b0028


def ready(r):
    frames = queue(r)
    r.store(PIN, 0)
    r.code.extend([(0xfe49d34a, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc), (GIVE, GIVE+10)])
    r.code = [(a, b) for a, b in r.code if not a <= SLEEP < b]
    r.store(DRIVER+48, RING)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.ctl_remove_cache(SEND, SEND+8)
    r.cpu.ctl_remove_cache(RELEASE, RELEASE+8)
    segment(r, 0xfe49d34b, SEND, [(FREE, (OUT,), 0), (0xfe49cdc4, (), 0),
                                   (0xfe311b20, (), 0), (0xfe49cc24, (), 0), (0xfe311b44, (), 0),
                                   (SLEEP, (20,), 0)])
    v.require(r.load(QUEUE+16) == 10 and r.load(HEAD) == MANAGER+40
              and r.load(DONE) == MANAGER and not r.load(LOCK+8), "before completion")
    return frames


def signal(r):
    segment(r, SEND+1, RELEASE, [])
    order(r, WORKER, MANAGER)
    v.require(r.load(CURRENT) == WORKER and r.load(HEAD) == MANAGER+40
              and r.load(HEAD+4) == MANAGER+40 and not r.load(DONE)
              and not r.load(DONE+8) and not r.load(LOCK+8) and r.load(Q) == CLIENT,
              "manager ready with setup consumed")


def exercise(r):
    ready(r)
    signal(r)


if __name__ == "__main__":
    run("v244", exercise, [], "64 worker completions leaving the timer linked before lock release")
