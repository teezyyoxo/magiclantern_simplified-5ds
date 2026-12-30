# SPDX-License-Identifier: GPL-2.0-or-later
"""V104. Observe both immediate driver callbacks during startup registration."""
from test_services import Replay
from test_startup_usb_access_budget import DRIVER, POST
from test_startup_usb_client_gate import (CLIENT, DECODE, LOOP, OWNER, PACKET, RECORD, TRACE, copy,
                                          prepare, receive, segment)
from test_usb_replay import run, v

ALT, CALLBACK = 0xa8a4, 0xfe572995
START = 0xfe0f5a10
START_CODE = [(START, START+24), (0xfe5729c2, 0xfe572a1a), (CALLBACK-1, 0xfe5729c2),
              (0xfe310e30, 0xfe310e4c), (0xfe3241ac, 0xfe3241d6), (0xfe49d86c, 0xfe49d898),
              (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)]


def posted(r, addr, number):
    def send(queue, ptr):
        v.require(r.load(ptr) == number and r.load(OWNER) == 1, "callback message")
        return 0
    return [TRACE, (0xfe326180, (82,), addr), (0xfe3f44e8, (addr, None, 36), copy(r)),
            (POST, (81, addr), send), TRACE]


def start(r, first, second):
    prepare(r)
    r.code.extend(START_CODE)
    r.cpu.mem_write(OWNER, bytes(20))
    for base, value, slot in ((ALT, first, 48), (DRIVER, second, 96)):
        r.store(base, value)
        r.cpu.mem_write(base+slot, bytes(8))
    callbacks = []
    for i, value in enumerate((first, second)):
        callbacks.extend([(TRACE[0], (50, 1, None, value), 0),
                          *posted(r, PACKET+64*i, 2 if value else 3)])
    tail = [(0xfe40d88e, (), 0), (0xfe11b08c, (), 0)]
    Replay.call(r, START+1, (66, 25, 4), 0, (0xfe2e49c8, (), 0), (0xfe326098, (36, 10), 82),
                (0xfe3f4470, (None, 16), 81), (0xfe3f4368, (None, 0), 83),
                (0xfe3f4360, (None, 25, 0, CLIENT+1, 0), 84), *callbacks, *tail)
    v.require([r.load(OWNER+i) for i in range(0, 20, 4)] == [1, 81, 84, 83, 82]
              and [r.load(p) for p in (ALT+48, ALT+52, DRIVER+96, DRIVER+100)]
              == [CALLBACK, 0, CALLBACK, 0], "client and callbacks installed")
    Replay.call(r, START+1, (66, 25, 4), 0, *tail)


def exercise(r):
    for a in (0, 1):
        for b in (0, 1):
            start(r, a, b)
            segment(r, CLIENT+1, LOOP, [])
            for i, value in enumerate((a, b)):
                receive(r, 2 if value else 3, PACKET+64*i)
                segment(r, DECODE+1, 0xfe57233a if value else LOOP, [])
                v.require(not r.load(RECORD+32), "before object construction")
                if value:
                    break


if __name__ == "__main__":
    run("v104", exercise, [], "256 registrations, 512 initial packets and 256 repeat calls")
