# SPDX-License-Identifier: GPL-2.0-or-later
"""V96. Follow the message 21 reply recheck through an input change."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_services import Replay
from test_startup_usb_access_budget import ACCESS, DRIVER, LOG, READ, WRITE
from test_startup_usb_flag_owners import READY, REPLY
from test_startup_usb_late_flags import setup_status
from test_startup_usb_setup_inputs import REGISTERED
from test_startup_usb_setup_send import read
from test_usb_replay import bundle, run, v, verify_v33

RECHECK, NOTE = 0xfe49d116, 0xfe3f3e0c
ENTER = (LOG, (0, 1), 0)
LEAVE = (NOTE, (0, 3), 0)


def reply(words):
    return [*(read(25+i, word) for i, word in enumerate(words)),
            (ACCESS, (WRITE, 24, REPLY), 0)]


def configure(r):
    setup_status(r)
    r.code.append((RECHECK, 0xfe49d236))
    r.store(DRIVER+60, 42)


def exercise(r):
    configure(r)
    r.store(REGISTERED, 0)
    Replay.call(r, RECHECK+1, (), 0, ENTER, LEAVE)
    r.store(REGISTERED, 1 << 16)
    for misses in (0, 1, 7):
        Replay.call(r, RECHECK+1, (), 0, ENTER, *([read(24, READY)]*misses),
                    read(24, REPLY), *reply((2, 0, 0, 0)))
    v.require(r.load(DRIVER+28) == 7 and not r.load(DRIVER), "setup remains separate")


def boundary(rom):
    r = Replay(rom)
    configure(r)
    r.cpu.hook_del(r.step_hook)
    for pc in (ACCESS, LOG, NOTE):
        r.cpu.hook_add(UC_HOOK_CODE, r.step, begin=pc, end=pc)
    for match, line in ((True, False), (False, False), (False, True)):
        r.store(REGISTERED, 1 << 16)

        def last(*args):
            r.store(REGISTERED, int(line) << 16)
            return REPLY if match else READY

        tail = reply((2, 0, 0, 0))
        if not match:
            tail = [(LOG, (0, 6), 0), *tail] if line else [LEAVE]
        Replay.call(r, RECHECK+1, (), 0, ENTER, *([read(24, READY)]*10000),
                    (ACCESS, (READ, 24, 0), last), *tail, limit=210000)
        v.require(r.load(DRIVER+28) == 7 and not r.load(DRIVER), "setup state")
    print("PASS: three message 21 rechecks at read 10001")


if __name__ == "__main__":
    run("v96", exercise, [], "256 notification reply controls")
    boundary(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
