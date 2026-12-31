# SPDX-License-Identifier: GPL-2.0-or-later
"""V257. Let the worker dequeue command 21 after signaling command 22."""
from test_startup_usb_handoff_callback import ACCESS, FIRST, READ, REPLY
from test_startup_usb_handoff_decode import FREE
from test_startup_usb_handoff_receive import DONE, NEXT, QUEUE, idle, until
from test_startup_usb_handoff_release import finish
from test_usb_replay import run, v

RECHECK = 0xfe49d45a


def notice(r, packet=FIRST):
    until(r, NEXT+1, RECHECK, (FREE, (packet,), 0))
    v.require(r.load(DONE+8) == 1, "completion before notice")


def sample(index, value):
    return (ACCESS, (READ, index, 0), value)


def exercise(r):
    finish(r, REPLY)
    notice(r)
    until(r, RECHECK+1, NEXT, sample(24, 0), sample(29, 0))
    v.require(r.load(QUEUE+16) == 10 and r.load(DONE+8) == 1, "notice complete")
    idle(r)


if __name__ == "__main__":
    run("v257", exercise, [], "64 queued reply notices drained after the sampled bit cleared")
