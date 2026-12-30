# SPDX-License-Identifier: GPL-2.0-or-later
"""V145. Compare successive row owners and delivery to the common client queue."""
from test_services import Replay
from test_startup_usb_client_gate import PACKET, TRACE
from test_startup_usb_client_queue import posted
from test_startup_usb_pair_handles import (BLOCK, FRESH, OWNER, TYPES, USB, build, prepare_usb, row)
from test_usb_replay import run, v

READY, ACK = 0xfe3f43c8, 0xfe3f3dc0


def delivery(r, obj, kind, token):
    fn, context, storage = row(r, kind)
    v.require((context, storage) == (obj, obj+40), "current registration")
    Replay.call(r, fn, (context, token), None, (READY, (83, 1), 0), *posted(r, PACKET, 5))
    v.require(r.load(PACKET+4) == token, "event argument")
    Replay.call(r, r.load(USB+4), (r.load(USB+8),), None, TRACE, (ACK, (83, 1), 0))


def exercise(r):
    prepare_usb(r)
    r.code.extend([(0xfe5720c0, 0xfe572108), (0xfe571e4c, 0xfe571e94),
                   (0xfe572094, 0xfe5720a2)])
    build(r, BLOCK)
    build(r, FRESH, 100)
    for kind in TYPES:
        delivery(r, FRESH, kind, 30+kind)
    r.store(OWNER, 0)
    for kind in TYPES:
        fn, context, _ = row(r, kind)
        Replay.call(r, fn, (context, 40+kind), None)
    Replay.call(r, r.load(USB+4), (0,), None)
    v.require(r.load(PACKET+4) == 32, "inactive owner skipped both callbacks")


if __name__ == "__main__":
    run("v145", exercise, [], "128 message 5 deliveries and 128 inactive owner comparisons")
