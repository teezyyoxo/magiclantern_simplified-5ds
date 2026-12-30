# SPDX-License-Identifier: GPL-2.0-or-later
"""V133. Follow pool records through both channels and the event dispatcher."""
from test_services import STACK
from test_startup_usb_access_budget import BLOCK
from test_startup_usb_alt_route import BASE, Replay, config
from test_usb_replay import run, v

BUILD, DELIVER, POST = 0xfe4dd9d4, 0xfe4dd8c8, 0xfe4644fe
DISPATCH, RELEASE = 0xfe3f4420, 0xfe3261ce
ITEM = BLOCK+768
ALLOC = (0xfe326180, (214,), ITEM)


def ready(r):
    config(r)
    r.code.extend([(BUILD, 0xfe4dda1a), (DELIVER, 0xfe4dd8f0)])
    r.store(STACK+4, 44)
    r.store(STACK+8, 55)


def packet(r, group, event):
    pipe = 212 if group == 3 else 210
    Replay.call(r, BUILD+1, (event, 11, group, 22, 33), 0, ALLOC,
                (POST, (pipe, 0, event, ITEM, 28), 0))
    v.require([r.load(ITEM+i) for i in range(0, 28, 4)] == [11, group, 22, 33, 44, 55, event],
              "pool record")


def exercise(r):
    ready(r)
    for group in (0, 3, 4):
        for code in (0, 1, 2, 3, 4):
            packet(r, group, code)
            Replay.call(r, DELIVER+1, (0, code, ITEM, 28), 0,
                        (DISPATCH, (104+group*2, 0, code, ITEM, 28), 0),
                        (RELEASE, (r.load(BASE+24), ITEM), 0))


if __name__ == "__main__":
    run("v133", exercise, [], "960 pool records routed through two channels with matching release")
