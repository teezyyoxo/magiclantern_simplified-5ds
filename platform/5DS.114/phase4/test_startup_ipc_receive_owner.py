# SPDX-License-Identifier: GPL-2.0-or-later
"""V661–670. Distinguish the extra registry lookup from callback delivery."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1

from test_services import Replay
from test_startup_ipc_receive_signal import COMMAND, SECOND, fresh, install
from test_startup_request import DRIVER, INFO, LINK, PORT, RX, VECTOR
from test_startup_resource import DEBUG, RPC
from test_startup_usb_power_gui import page
from test_usb_replay import bundle, run, v, verify_v33

ALTERNATE, STANDARD = 0x1807, 0x100b
TABLE, MARKER = 0x115200, 0x6094
REGISTRY, DISPATCH = 0x53b8, 0xfe187df5
WRAPPERS = {ALTERNATE: 0xfe18c365, STANDARD: 0xfe18c345}


def setup(r, role, keys, active=True):
    out, sense = install(r, role)
    page(r, MARKER)
    r.code.extend([*RPC, (0xfe3f3cce, 0xfe3f3cd8), (0xfe187df4, 0xfe187e10),
                   (0xfe18c344, 0xfe18c350), (0xfe18c364, 0xfe18c370)])
    r.store(REGISTRY, int(active))
    r.store(REGISTRY+4, TABLE)
    r.store(REGISTRY+20, 0x56)
    r.store(REGISTRY+32, 0)
    r.store(0x6084, role)
    r.store(MARKER, 0)
    r.store(sense, 0)
    r.store(out, 0)
    Replay.call(r, 0xfe49fea9, (), TABLE, (0xfe3f4510, (16,), TABLE))
    for i, key in enumerate(keys):
        args = (DISPATCH, 0)
        if key == COMMAND:
            # Positive control only. No local wrapper was identified for this key.
            args = (key, *args)
        log = [(0x8000702c, (64, 22), 0)] if key == ALTERNATE else []
        Replay.call(r, WRAPPERS.get(key, 0x80003417), args, 0, DEBUG,
                    (0x8000700c, (0x56, 0), 0), (0xfe3f4530, (0, 1), 0),
                    (0xfe3f4510, (20,), TABLE+32+20*i), *log, (0x80007004, (0x56,), 0))
    v.require(r.load(REGISTRY+32) == int(ALTERNATE in keys), "extra lookup flag")
    return out


def deliver(r, role, keys, word, active=True):
    out = setup(r, role, keys, active)
    key = word & 0xffff
    hit = active and key in keys
    trace = []

    def lookup(cpu, pc, size, data):
        trace.append(cpu.reg_read(UC_ARM_REG_R1))
        v.require(r.load(out) == SECOND, "release before lookup")

    hook = r.cpu.hook_add(UC_HOOK_CODE, lookup, begin=0x80006f1c, end=0x80006f1c)
    calls = [DRIVER, DRIVER, INFO]
    expected = []
    if active:
        calls.append(DEBUG)
        expected.append(key)
        if hit:
            calls.append((0xfe3f4530, (0x94, 3), 0))
        else:
            calls.append((0x8000702c, (64, 6, None, key, 25), 0))
        if ALTERNATE in keys and key != ALTERNATE:
            expected.append(ALTERNATE)
    else:
        calls.append((0x8000702c, (64, 6), 0))
    r.store(PORT+0x48, word)
    r.store(PORT+0x68, 0)
    try:
        Replay.call(r, r.load(VECTOR+8*RX), (0,), None, *calls)
    finally:
        r.cpu.hook_del(hook)
    v.require(trace == expected and r.load(MARKER) == int(hit) and not r.load(LINK)
              and r.load(out) == SECOND, "receipt, exact lookup and delivery")
    return trace, hit


def exercise(r):
    for key in WRAPPERS:
        deliver(r, 0, (key,), 0x1000000 | COMMAND)
        deliver(r, 0, (key,), 0x1000000 | key)


def sweep(rom):
    for role in (0, 1):
        for keys in ((), (STANDARD,), (ALTERNATE,), (ALTERNATE, COMMAND), (COMMAND, ALTERNATE)):
            for key in (COMMAND, STANDARD, ALTERNATE):
                trace, hit = deliver(fresh(rom), role, keys, 0x1000000 | key)
                print("PASS: registry", role, keys, key, trace, hit)
        deliver(fresh(rom), role, (ALTERNATE,), 0x1000000 | ALTERNATE, active=False)
        print("PASS: inactive registry", role)


if __name__ == "__main__":
    run("v670", exercise, [], "64 registry checks with two stock wrappers and their direct controls")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
