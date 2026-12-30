# SPDX-License-Identifier: GPL-2.0-or-later
"""V137. Consume the interrupt packet with the channel worker."""
from test_startup_usb_alt_dispatch import DELIVER, DISPATCH, RELEASE
from test_startup_usb_alt_mask import EVENT_TWO, PORT, Replay, fire, wired
from test_startup_usb_alt_queue import ENV, FREE, ITEM, PIPE
from test_usb_replay import run, v

TASK, RECEIVE = 0xfe4643c2, 0xfe3f4498
WRAP, BODY = ENV+32, ITEM+64


def pending(r):
    wired(r)
    fire(r, EVENT_TWO, 0)
    r.code.append((0xfe464370, 0xfe4643fc))
    r.store(PIPE+8, 1)
    r.store(PIPE+24, DELIVER+1)


def take(r, running=True):
    def consume(handle, dest, timeout):
        r.store(dest, WRAP)
        if not running:
            r.store(PIPE+8, 0)
        return 0

    def retire(ptr):
        r.cpu.mem_write(ptr, bytes([0xa5])*16)
        return 0
    return [(RECEIVE, (226, None, 0), consume), (FREE, (WRAP,), retire)]


def finish(r):
    def release(pool, ptr):
        v.require(r.load(WRAP) == 0xa5a5a5a5 and r.load(ptr+24) == 2, "release order")
        r.cpu.mem_write(ptr, bytes([0xa5])*28)
        r.store(PIPE+8, 0)  # Stop after one turn.
        return 0
    return (RELEASE, (214, BODY), release)


def exercise(r):
    for running in (True, False):
        pending(r)
        tail = [(DISPATCH, (112, 0, 2, BODY, 28), 112), finish(r)] if running else []
        Replay.call(r, TASK+1, (PIPE,), None, *take(r, running), *tail)
        v.require(r.load(WRAP) == 0xa5a5a5a5 and r.load(PORT+4) == EVENT_TWO
                  and r.load(BODY+24) == (0xa5a5a5a5 if running else 2), "worker gate")


if __name__ == "__main__":
    run("v137", exercise, [], "128 channel receives with 64 live deliveries and 64 stopped controls")
