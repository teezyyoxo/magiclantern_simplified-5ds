# SPDX-License-Identifier: GPL-2.0-or-later
"""V551–560. Install the processor interrupt and distinguish its two semaphore routes."""
from pathlib import Path
import sys

from test_startup_request import SYNC, VECTOR
from test_startup_usb_abort_review import call
from test_startup_usb_power_request import (CURRENT, MANAGER, POWER_TASK, STAGES, Replay,
                                            request, suspended, words)
from test_startup_usb_power_recovery import TRACE, TX, BELL
from test_startup_usb_bulk_recovery import DONE, PRIVATE, WORKER
from test_usb_replay import bundle, run, v, verify_v33

LINK, STATUS, PENDING = 0xaf48, 0xb050, 0xb054
OWNER, ACK = 80, 82
GIVE, TAKE = 0x80007004, 0x8000700c
CONTROL = 0xd0030d00
VECTOR_CODE = [(0x80008694, 0x800086e6), (0x80006ffc, 0x80007000),
               (0x1774, 0x17a2), (0x1d2c, 0x1d30), (0xfe2fbe18, 0xfe2fbe3a),
               (0xfe27d9f0, 0xfe27da06)]


def semaphore(r, handle):
    return r.load(0x5d38)+24*(handle//2-1)


def setup(r, role, credit=0):
    saved = r.cpu.context_save()
    for page in (0x1a000, TX & ~4095, BELL & ~4095, 0xd4013000, CONTROL & ~4095, 0xd20b0000):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([*VECTOR_CODE, *SYNC, (GIVE, GIVE+4), (TAKE, TAKE+4)])
    r.store(0x46b4, ACK//2)
    for handle, count in ((OWNER, credit), (ACK, 0)):
        obj = semaphore(r, handle)
        r.cpu.mem_write(obj, bytes(24))
        r.store(obj+8, count)
        r.store(obj+12, 1)
    r.store(LINK+4, OWNER)
    r.store(LINK+8, ACK)
    r.store(LINK+24, r.load(0x800040e8))
    r.store(LINK+40, 0)
    r.store(LINK+44, 0)
    r.store(LINK+48, 1-role)
    r.store(LINK+68, 0x1000 if role else 0x100)
    r.store(PENDING, 0)
    r.store(0xb058, 1)
    line = 0xca if role else 0x8a
    entry = VECTOR+8*line
    r.cpu.mem_write(entry, bytes(8))
    result = call(r, 0x80008695, (role,), (TRACE, (0x3f, 1, None, role), 0), (0x1d24, (line,), 0))
    address = 0xd4013020+16*role
    v.require(not result and words(r, entry, 2) == (0x8000864d, 0)
              and r.load(STATUS) == address and r.load(address) == 0x38,
              "installed completion line")
    r.cpu.context_restore(saved)
    return entry


def complete(r, entry, alternate=False):
    saved = r.cpu.context_save()
    r.store(CURRENT+4, 1)
    extra = [(0x80006fc4, (0x3e,), 0)] if alternate else []
    call(r, r.load(entry), (r.load(entry+4),), (TRACE, (0x3f, 1), 0),
         (TRACE, (0x3e, 1, None, int(alternate)), 0), *extra)
    r.store(CURRENT+4, 0)
    r.cpu.context_restore(saved)


def trial(r, stage, role, mode):
    request(r, stage)
    entry = setup(r, role)
    alternate = mode != "normal"
    deferred = mode == "deferred"
    r.store(LINK+40, int(alternate))
    r.store(LINK+44, int(deferred))
    r.store(TX-4, 17)
    r.store(TX-8, 0)
    complete(r, entry, alternate)
    v.require(r.load(semaphore(r, ACK)+8) == int(not alternate)
              and r.load(semaphore(r, OWNER)+8) == int(alternate)
              and not r.load(LINK+40) and not r.load(LINK+44)
              and r.load(TX-4) == (0 if alternate else 17) and r.load(TX-8) == int(deferred)
              and r.load(CONTROL) == 4*alternate, "completion routing")
    v.require(r.load(CURRENT) == POWER_TASK and suspended(r, MANAGER)
              and r.load(PRIVATE) == WORKER and not r.load(DONE+8), "USB remains parked")


def exercise(r):
    trial(r, "header", 0, "normal")


def sweep(rom):
    for stage in STAGES:
        for role in (0, 1):
            for mode in ("normal", "alternate", "deferred"):
                r = Replay(rom)
                trial(r, stage, role, mode)
                print("PASS: vector", stage, role, mode, "owner", r.load(semaphore(r, OWNER)+8),
                      "completion", r.load(semaphore(r, ACK)+8))


if __name__ == "__main__":
    run("v560", exercise, [], "64 registered processor interrupts with independent USB suspension")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
