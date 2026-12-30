# SPDX-License-Identifier: GPL-2.0-or-later
"""V85. Check receive readiness, stride and the last register-27 sample."""
from pathlib import Path
import sys

from test_services import FAIL, Replay
from test_startup_usb_access_budget import LEVEL, LOG
from test_startup_usb_setup_send import (BUFFER, ERROR, begin, gate, observe, read, write)
from test_startup_usb_setup_poll import prepare
from test_startup_usb_status import ACCESS, READ
from test_usb_replay import bundle, run, v, verify_v33

RECEIVE, IN = 0xfe49ca3e, 0xfe3def4c
BODY = [(RECEIVE, 0xfe49ca7c), (0xfe49cb1c, 0xfe49cc24), (0xfe49ca16, 0xfe49ca1a)]


def receive(base, stride=512, blocks=1, transfer=0):
    calls = [*begin(2, True), read(14, stride), read(13, 0x8000),
             write(9, 0x800), write(2, 0x847), read(27, 2)]
    for i in range(blocks):
        if i:
            calls.extend(gate(29, 4))
        calls.append((IN, (base+i*stride*2, 1024, 1, 3), transfer))
    # The receive tail selects READ again, even with the masked argument.
    return [*calls, read(13, 0x8b01), (ACCESS, (READ, 13, 0x8a01), 0)]


def exercise(r):
    prepare(r)
    r.code.extend(BODY)
    args = (2, 1024, BUFFER)
    for stride, blocks in ((512, 1), (256, 2)):
        Replay.call(r, RECEIVE+1, args, 0, *receive(BUFFER, stride, blocks), limit=40000)
    r.store(LEVEL, 0)
    Replay.call(r, RECEIVE+1, args, FAIL, (LOG, (0, 3), 0))


def limits(rom):
    r = observe(rom, BODY, [IN])
    args = (2, 1024, BUFFER)
    normal = receive(BUFFER)
    for hits in (9999, 10000):
        tail = normal[6:] if hits == 9999 else [read(13, 0x8000), ERROR]
        Replay.call(r, RECEIVE+1, args, 0 if hits == 9999 else FAIL, *normal[:6],
                    *([read(13, 0)]*(hits-1)), *tail, limit=41000000)
    for hits in (9999, 10000):
        tail = normal[9:] if hits == 9999 else [read(27, 1), ERROR]
        Replay.call(r, RECEIVE+1, args, 0 if hits == 9999 else FAIL, *normal[:9],
                    *([read(27, 0x44)]*(hits-1)), *tail, limit=301000000)
    print("PASS: receive matched on 9999 and failed on 10000 at both gates")


if __name__ == "__main__":
    run("v85", exercise, [], "192 receive controls")
    limits(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
