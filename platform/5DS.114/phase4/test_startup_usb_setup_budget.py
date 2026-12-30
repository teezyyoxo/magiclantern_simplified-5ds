# SPDX-License-Identifier: GPL-2.0-or-later
"""V82. Count setup sleep requests before and between complete status polls."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_services import Replay
from test_startup_usb_access_budget import (ACCESS, DRIVER, GIVE, LOG, NATIVE, PIN, READ,
                                            accesses, setup)
from test_startup_usb_flag_owners import BUS, READY, REPLY
from test_usb_replay import bundle, v, verify_v33

ENTRY, SLEEP, LEVEL = 0xfe49cdfb, 0xfe3f4500, 0xd20b0028
ALLOC, RELEASE = 0xfe3f43f0, 0xfe3f44c8
A, B, X, Y = 0x400000, 0x480000, 0x510000, 0x510800
CONTROL = 0xfe74be08
NOTE = (LOG, (0, 6), 0)
PIN_CHECK = [(0xfe310cac, (), LEVEL), (PIN, (LEVEL,), 1)]


def start(r, accepted=True):
    # Check the boundaries of allocation, bulk transfer and peer response.
    # Use synthetic buffer handles. No input image is copied to a device.
    def answer(channel, length, dest):
        r.cpu.mem_write(dest, bytes((0x57, 0x42, 0, 0)) if accepted else bytes(4))
        return 0

    alloc = [(ALLOC, (size,), buf) for buf, size in
             ((A, 400000), (B, 400000), (X, 2048), (Y, 2048))]
    calls = [*alloc, (0xfe3f4528, (A, 0, 0x24998), A), (0xfe49dd62, (A, B, None), 0),
             *((ACCESS, (READ, index, 0), 0) for index in (3, 1, 2)),
             (0xfe49dd62, (X, B, None), 0), (0xfe49c90c, (0, 1024, X), 0),
             (0xfe49ca3e, (2, 1024, Y), answer)]
    if accepted:
        calls.extend([(0xfe49c90c, (1, 0x49400, A), 0), (LOG, (0, 1), 0)])
    else:
        calls.extend([NOTE, (LOG, (0, 3), 0)])
    calls.extend((RELEASE, (buf,), 0) for buf in (A, B, X, Y))
    if not accepted:
        calls.extend([*PIN_CHECK, NOTE])
    return calls


def exercise(rom, failure=None, accepted=True):
    r = Replay(rom)
    setup(r)
    r.cpu.mem_map(X, 4096)
    r.store(DRIVER+20, 55)
    r.store(DRIVER+32, 0)
    r.code = [*NATIVE, (0xfe49cc24, 0xfe49ce90), (0xfe49c8da, 0xfe49c90c)]
    delays, spins = [], 0

    def sleep(ms):
        delays.append(ms)
        return 0

    def count(cpu, pc, size, data):
        nonlocal spins
        spins += 1

    r.cpu.hook_add(UC_HOOK_CODE, count, begin=0xfe49cda2, end=0xfe49cda2)
    prepare = [(SLEEP, (20,), sleep), (BUS, (CONTROL, 4, 1), 0), (BUS, (CONTROL, 4, 17), 0)]
    pause = [(SLEEP, (20,), sleep), (PIN, (LEVEL,), 1)]
    ok = [(ACCESS, (op, reg-0x81, value), result) for op, reg, value, result in accesses(2, 0)]
    calls = [*prepare, (0xfe311b20, (), 0), *start(r, accepted), (0xfe311b44, (), 0), *pause]
    if failure:
        # After exhaustion there is one more read for diagnostics. Supply
        # the requested bit there to check whether it still counts as success.
        missing = REPLY if failure == "ready" else READY
        if failure == "reply":
            calls.extend(ok[:6])
        calls.extend([(ACCESS, (READ, 24, 0), missing)]*10001)
        calls.append((ACCESS, (READ, 24, 0), missing ^ (READY | REPLY)))
        if failure == "reply":
            calls.extend([*PIN_CHECK, NOTE])
        calls.extend([*PIN_CHECK, (LOG, (0, 1), 0), (BUS, (CONTROL, 4, 0), 0),
                      (SLEEP, (10,), sleep), *prepare, *start(r), *pause])
    calls.extend([*ok, (GIVE, (55,), 0)])
    Replay.call(r, ENTRY, (), 0, *calls, limit=350000)
    v.require(delays == ([20, 20, 10, 20, 20] if failure else [20, 20])
              and spins == 10000*(int(accepted)+int(bool(failure)))
              and r.load(DRIVER+28) == 2 and r.load(DRIVER) == 1, "setup budget")
    print("PASS: setup reply accepted", accepted, "exhaustion", failure,
          "requested ms", sum(delays), "spin iterations", spins)


if __name__ == "__main__":
    image = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for flag in (None, "ready", "reply"):
        exercise(image, flag)
    exercise(image, accepted=False)
    print("LIMIT: supplied inputs and service results. No device or elapsed-time measurement.")
