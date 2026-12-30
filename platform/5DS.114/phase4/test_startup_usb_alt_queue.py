# SPDX-License-Identifier: GPL-2.0-or-later
"""V134. Check envelope ownership on the main channel for group 4."""
from test_startup_usb_alt_dispatch import ALLOC, BASE, BUILD, ITEM, POST, Replay, ready
from test_usb_replay import run, v

PIPE, ENV = ITEM+128, ITEM+256
SEND, FREE = 0xfe3f4490, 0xfe3f4520


def channel(r, valid=True):
    ready(r)
    r.code.append((POST, 0xfe464540))
    r.store(BASE+20, PIPE)
    r.store(PIPE, r.load(0xfea021ac) ^ int(not valid))
    r.store(PIPE+16, 226)


def queue(r, event, item=ITEM, env=ENV, reject=0):
    def accepted(handle, ptr):
        v.require([r.load(ptr+i) for i in (0, 4, 8, 12)] == [0, event, item, 28], "envelope")
        return reject
    calls = [(0xfe326180, (214,), item), (0xfe3f4510, (16,), env), (SEND, (226, env), accepted)]
    if reject:
        calls.append((FREE, (env,), 0))
    return calls


def exercise(r):
    for result in (0, 1, 7):
        channel(r, result != 7)
        for code in (0, 2, 4):
            calls = [ALLOC] if result == 7 else queue(r, code, reject=result)
            Replay.call(r, BUILD+1, (code, 11, 4, 22, 33), result, *calls)
            v.require(r.load(ITEM+4) == 4 and r.load(ITEM+24) == code, "pooled item retained")


if __name__ == "__main__":
    run("v134", exercise, [], "576 queue attempts with 192 send rejections and 192 invalid channel controls")
