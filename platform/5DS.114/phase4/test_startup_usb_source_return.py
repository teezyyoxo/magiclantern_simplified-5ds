# SPDX-License-Identifier: GPL-2.0-or-later
"""V182. Run the choice through setup and watch the registered client post."""
from test_startup_usb_client_queue import PACKET, posted
from test_startup_usb_client_start import BUILDER, LOG, OUT, post
from test_startup_usb_source_driver import (CLAIM, CONFIG, DECISION, DRIVER, INFO, NOTE, NOTIFY,
                                            PREFIX, RELEASE, SAVED, decide, ready, state, timer)
from test_usb_replay import run, v

DEST = PACKET+128
WAIT = (CLAIM[0], (71, 15000), 0)


def setup_call(r):
    ready(r)
    r.store(CONFIG+84, 0)
    r.store(CONFIG+116, 2)
    r.store(DRIVER+44, 0)
    r.code.extend([*BUILDER, (0xfe49ddf0, 0xfe49ddfe)])


def open_post(r):
    batch = posted(r, DEST, 2)
    queue, args, send = batch[3]

    def capture(handle, ptr):
        v.require(state(r) == (0, 0, 0, 0) and not r.load(SAVED)
                  and r.load(DRIVER) == 1, "open before selector")
        return send(handle, ptr)

    batch[3] = (queue, args, capture)
    return [(LOG, (50, 1, None, 1), 0), *batch]


def exercise(r):
    for handle in (0, 72):
        setup_call(r)
        decide(r, 0, DECISION, *PREFIX, INFO, CLAIM, *post(r, 24), WAIT,
               *open_post(r), RELEASE, NOTE, NOTIFY, timer(handle))
        v.require(state(r) == (2, 2, 2, 0) and r.load(SAVED) == handle and r.load(OUT) == 24
                  and [r.load(PACKET+i) for i in (0, 64, 128)] == [3, 3, 2], "post then selection")


if __name__ == "__main__":
    run("v182", exercise, [], "128 open callbacks before selector publication and timer registration")
