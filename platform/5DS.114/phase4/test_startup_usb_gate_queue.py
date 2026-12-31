# SPDX-License-Identifier: GPL-2.0-or-later
"""V243. Route command 24 through a ten-entry driver queue on the third stack."""
from test_startup_usb_client_start import OUT
from test_startup_usb_gate_timer import (CLIENT, CURRENT, DONE, HEAD, LOCK, MANAGER, PROGRAM,
                                         Q, SWITCH, WAIT24, WORKER, order, origin, schedule,
                                         segment, separate, start)
from test_startup_usb_gate_wait import DECIDE, DECISION, DRIVER, INFO, POST, PREFIX, post
from test_startup_usb_priority_block import BLOCK, BUFFER, HANDLE
from test_usb_replay import run, v

OTHER, QUEUE, RING, MAIL = HANDLE-2, Q-44, BUFFER+128, BUFFER+192


def queue(r):
    client = start(r)
    schedule(r)
    r.store(DRIVER+24, OTHER)
    r.cpu.mem_write(QUEUE, bytes(44))
    r.store(QUEUE+16, 10)
    r.store(QUEUE+20, RING)
    r.store(QUEUE+36, 0x10000)
    r.code.append((POST, POST+4))
    segment(r, DECIDE+1, WAIT24, [DECISION, *PREFIX, INFO, post(r, 24)[0]])
    v.require(r.load(QUEUE+16) == 0x1000a and r.load(RING) == OUT
              and [r.load(OUT+i) for i in (0, 4, 8)] == [24, 0, 0], "queued 24")
    segment(r, WAIT24+1, SWITCH, [origin(r), (PROGRAM, (15, 0), 0)])
    order(r, WORKER)
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(DONE) == MANAGER
              and r.load(HEAD) == MANAGER+40 and not r.load(LOCK+8), "blocked pair")
    return client, r.cpu.context_save()


def receive(r):
    frames = queue(r)
    v.require(not separate(r, BLOCK, (OTHER, MAIL, 0)) and r.load(MAIL) == OUT
              and r.load(QUEUE+16) == 10 and r.load(OUT) == 24, "worker received 24")
    return frames


def exercise(r):
    receive(r)


if __name__ == "__main__":
    run("v243", exercise, [], "64 native driver queue posts and receives while manager and client both wait")
