# SPDX-License-Identifier: GPL-2.0-or-later
"""V86. Join the three setup transfers to the status sample and completion."""
from pathlib import Path
import sys

from test_services import Replay
from test_startup_usb_access_budget import ACCESS, DRIVER, GIVE, LOG, NATIVE, PIN, accesses
from test_startup_usb_flag_owners import BUS
from test_startup_usb_setup_budget import CONTROL, ENTRY, LEVEL, SLEEP, X, Y, start
from test_startup_usb_setup_poll import LINE, prepare
from test_startup_usb_setup_receive import BODY, IN, RECEIVE, receive
from test_startup_usb_setup_send import HEADER, OUT, SEND, transmit
from test_usb_replay import bundle, run, v, verify_v33

BLOCKS = 0x49400 // 1024


def configure(r):
    prepare(r)
    r.code.extend([HEADER, *BODY, *NATIVE, (0xfe49cc24, 0xfe49ce90)])
    if not any(lo <= X and Y+1024 <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(X, 4096)
    r.store(DRIVER+20, 55)
    r.store(DRIVER+32, 0)


def plan(r, stop=None):
    calls = [(SLEEP, (20,), 0), (BUS, (CONTROL, 4, 1), 0), (BUS, (CONTROL, 4, 17), 0),
             (0xfe311b20, (), 0)]

    def restore(*args):
        r.store(LEVEL, 1 << 16)
        return 0

    def drop(*args):
        r.store(LEVEL, 0)
        return 0

    def reply(dest, length, a, b):
        r.cpu.mem_write(dest, bytes((0x57, 0x42, 0, 0)))
        return 0

    for pc, args, result in start(r, stop != "receive"):
        if pc in (LINE, PIN):
            continue
        if pc not in (SEND, RECEIVE):
            calls.append((pc, args, result))
            continue
        channel, length, base = args
        if channel == 2:
            block = receive(base, transfer=reply)
        else:
            block = transmit(channel, base, length//1024)
        if stop == ("header", "payload", "receive")[channel]:
            # Drop the input before the first gate or after block one.
            if channel == 1:
                calls.extend(block[:10])
                v.require(calls[-1][0] == OUT, "first payload block")
            pc, args, previous = calls.pop()
            v.require(previous == 0, "controlled line change")
            calls.extend([(pc, args, drop), (LOG, (0, 3), restore)])
        else:
            calls.extend(block)
    calls.extend([(0xfe311b44, (), 0), (SLEEP, (20,), 0)])
    calls.extend((ACCESS, (op, reg-0x81, value), result)
                 for op, reg, value, result in accesses(2, 0))
    return [*calls, (GIVE, (55,), 0)]


def check(r, stop, expected):
    configure(r)
    calls = plan(r, stop)
    Replay.call(r, ENTRY, (), 0, *calls, limit=300000)
    v.require([sum(pc == service for pc, _, _ in calls) for service in (OUT, IN)] == expected,
              "transfer counts")
    v.require(r.load(DRIVER+28) == 2 and r.load(DRIVER) == 1, "final status")
    return sum(pc == ACCESS for pc, _, _ in calls)


def exercise(r):
    v.require(check(r, "receive", [1, 0]) == 24, "short setup")


def paths(rom):
    for stop, expected, accesses_expected in (
            (None, [BLOCKS+1, 1], 335), ("header", [BLOCKS, 1], 326),
            ("receive", [1, 0], 24), ("payload", [2, 1], 41)):
        count = check(Replay(rom), stop, expected)
        v.require(count == accesses_expected, "register count")
        print("PASS: line change", stop, "out/in", expected, "register calls", count)


if __name__ == "__main__":
    run("v86", exercise, [], "64 receive-stop controls")
    paths(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
