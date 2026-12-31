# SPDX-License-Identifier: GPL-2.0-or-later
"""V264. Route the callback into the blocked client receive."""
from test_startup_usb_client_queue import posted
from test_startup_usb_handoff_dispatch import NEXT, sample
from test_startup_usb_handoff_release import order
from test_startup_usb_handoff_reply import CLIENT, CURRENT, DONE, PACK, Q, WORKER, choose, until
from test_usb_replay import run, v

MESSAGE = 0x385600


def deliver(r):
    client = choose(r)
    calls = posted(r, MESSAGE, 10)
    until(r, PACK+1, NEXT, *calls[:3], calls[-1], sample(29, 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(MESSAGE) == 10 and not r.load(Q) and r.load(Q+16) == 16
              and r.load(CURRENT) == WORKER and r.load(DONE+8) == 1, "direct wake")
    return client


def exercise(r):
    deliver(r)


if __name__ == "__main__":
    run("v264", exercise, [], "64 direct packet 10 deliveries with the driver still running")
