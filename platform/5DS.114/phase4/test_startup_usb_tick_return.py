# SPDX-License-Identifier: GPL-2.0-or-later
"""V232. Compare interrupt return with and without a preceding rotation."""
from test_startup_usb_tick_switch import (CLIENT, CURRENT, MANAGER, REQUEST, SELF, Replay,
                                           order, pair)
from test_usb_replay import run, v

EXIT, NEXT, OLD = 0x80000ad7, 0x105300, 0x105304


def irq_return(r, selected):
    r.code.extend([(EXIT-1, 0x80000b10), (0x800008ee, 0x800008f2)])
    r.store(CURRENT+4, 0)
    before = r.load(CURRENT)
    r.store(OLD, 0)
    r.store(NEXT, 0)
    Replay.call(r, EXIT, (NEXT, OLD), None)
    v.require(r.load(CURRENT) == selected, "return selection")
    if selected == before:
        v.require(not r.load(NEXT) and not r.load(OLD), "no context handoff")
    else:
        v.require(r.load(NEXT) == selected+80 and r.load(OLD) == before+80, "context slots")


def exercise(r):
    for rotated in (False, True):
        pair(r)
        r.store(CURRENT+4, 1)
        if rotated:
            Replay.call(r, REQUEST, (SELF,), 0)
            order(r, CLIENT, MANAGER)
        v.require(r.load(CURRENT) == MANAGER, "manager until interrupt return")
        irq_return(r, CLIENT if rotated else MANAGER)


if __name__ == "__main__":
    run("v232", exercise, [], "128 interrupt returns with and without an explicit rotation")
