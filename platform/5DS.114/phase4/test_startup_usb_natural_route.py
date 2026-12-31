# SPDX-License-Identifier: GPL-2.0-or-later
"""V280. Enable the alternate client with a distinct lock on the same kernel."""
from test_startup_usb_client_sender import ENTER, LEAVE, LOG, state
from test_startup_usb_natural_event import ALT, DECODE, DONE, LOOP, RECORD, opened, until
from test_startup_usb_pair_open import allocate
from test_startup_usb_tick_late import POOL
from test_usb_replay import run, v

SECOND = 0x385800
ALT_LOCK = POOL+30*24


def activate(r):
    worker = opened(r)
    if not any(lo <= 0xd6000000 <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0xd6000000, 4096)
    r.code.extend([(0xfe32417e, 0xfe3241ac), (0xfe4d315a, 0xfe4d3176),
                   (0xfe323f48, 0xfe323f4e), (0xfe324030, 0xfe3240ce)])
    v.require(r.load(ALT+20) == 62 and not r.load(ALT+8), "alternate lock")
    r.cpu.mem_write(ALT_LOCK, bytes(24))
    r.store(ALT_LOCK+8, 1)
    r.store(ALT_LOCK+12, 1)
    calls = allocate(r, SECOND, 100)
    calls[4:7] = [(0xfe496f4e, (64, n, 0xfe5720e3, SECOND+40, SECOND), 0) for n in (1, 2)]
    calls.insert(6, (0xfe496ee2, (64, 0xfe5720c1, 0), 0))
    until(r, DECODE+1, LOOP, *calls, (0xfe4dd2ca, (), 0), *([ENTER, LEAVE]*4),
          (LOG, (49, 1), 0), ENTER, (0xfe3f3daa, (7,), 0))
    v.require(r.load(ALT_LOCK+8) == r.load(DONE+8) == 1 and r.load(RECORD+32) == SECOND
              and r.load(SECOND+64) == 64 and r.load(ALT+8) == 1 and state(r) == (1, 1, 0, 2),
              "alternate enabled with USB credit")
    return worker


def exercise(r):
    activate(r)


if __name__ == "__main__":
    run("v280", exercise, [], "64 alternate enables using a separate lock and retaining the USB completion")
