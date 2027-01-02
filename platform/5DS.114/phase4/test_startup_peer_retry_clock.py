# SPDX-License-Identifier: GPL-2.0-or-later
"""V1121–1130. Separate repeated ready polls, a second event and a wire resend."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ

from test_services import Replay
from test_startup_peer_reply_owner import (ACQUIRE, ACTION, BELL, CTX, DRIVER, JOB, LINK, PORT,
                                           REPORT, TAKE, TRACE, WRITE, configure)
from test_startup_stage_peer_response import INFO, submit
from test_usb_replay import bundle, run, v, verify_v33

HEADER, BUSY = 0x80007f89, 0x8000850b


def event(r, row):
    entry = ACTION+3*32+row*8
    action = r.load(entry+4)
    v.require(action == (BUSY if row & 1 else HEADER) and r.load(entry) == (row | 1),
              "send state transition")
    return action


def trial(r, role, row, fault, delay):
    history = configure(r, role, False)
    r.cpu.mem_write(JOB, bytes(48))
    submit(r)
    r.code.extend([(HEADER-1, 0x80007fb8), (BUSY-1, 0x80008524)])
    r.code = [(a, b) for a, b in r.code if not a <= TAKE < b]
    v.require(r.load(LINK+4) == 100 and r.load(LINK+8) == 102 and r.load(CTX+28) == JOB,
              "actual submitted record")
    before = bytes(r.cpu.mem_read(JOB, 48))
    polls = []

    def ready(*_):
        busy = len(polls) % (delay+1) != delay
        r.store(PORT+32, 0 if busy else 16)
        polls.append(busy)

    r.cpu.hook_add(UC_HOOK_MEM_READ, ready, begin=PORT+32, end=PORT+32)
    steps = [INFO, DRIVER, ACQUIRE, (TAKE, (100, 30000), 9 if fault == "owner" else 0)]
    expected = []
    if fault == "owner":
        steps.extend([(TRACE, (62, 6), 0), (REPORT, (None, None, 0x132), 0)])
    else:
        words = [0x0200fff2, 0x0400001c]
        words.extend(0x08000000 | int.from_bytes(before[i:i+2], "little") for i in range(0, 28, 2))
        steps.extend([DRIVER, *[DRIVER]*(len(words)*(delay+1)),
                      (TAKE, (102, 30000), 9 if fault == "completion" else 0)])
        if fault == "completion":
            steps.extend([(TRACE, (62, 6), 0), (REPORT, (None, None, 0x24c), 0)])
        steps.extend([(0x80007004, (100,), 0), (0x80006d06, (62,), 0)])
        expected = [(WRITE, word) for word in words]+[(BELL, 0x1000 if role else 0x100)]
    Replay.call(r, event(r, row), (CTX, JOB), 0x122, *steps, limit=5000)
    v.require(history == expected and polls == ([True]*delay+[False])*(16 if expected else 0),
              "exact transport output and ready reads")
    # Supply a second event with the active row returned by the table.
    for _ in range(2):
        Replay.call(r, event(r, row | 1), (CTX, JOB), 0x122,
                    (0x80006ff4, (0x122,), row | 1), (TRACE, (63, 38), 0))
        v.require(history == expected and r.load(CTX+28) == JOB
                  and r.cpu.mem_read(JOB, 48) == before
                  and len(polls) == (16*(delay+1) if expected else 0), "active row and record unchanged")
    return len(polls), len(history)


def exercise(r):
    trial(r, 0, 0, "completion", 1)


if __name__ == "__main__":
    run("v1130", exercise, [], "64 transmitter timeout checks with a repeated active event")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for role in (0, 1):
        for row in (0, 2):
            for fault in ("ok", "owner", "completion"):
                for delay in ((0,) if fault == "owner" else (0, 1, 3, 8)):
                    counts = trial(Replay(rom), role, row, fault, delay)
                    print("PASS: transport", role, row, fault, delay, *counts)
