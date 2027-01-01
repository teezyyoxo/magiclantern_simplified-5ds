# SPDX-License-Identifier: GPL-2.0-or-later
"""V651–660. Replay single-word reception and observe the signal before dispatch."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_PROT_EXEC, UC_PROT_READ

from test_services import Replay
from test_startup_request import DRIVER, INFO, LINK, PORT, RX, VECTOR
from test_startup_usb_ipc_vector import VECTOR_CODE
from test_startup_usb_power_gui import page
from test_usb_replay import bundle, run, v, verify_v33

COMMAND, PACKED = 0x180f, 0x0100180f
FIRST, SECOND = 0xc0003, 0xd0002
CONTEXT, ARG = 0x115000, 0x115100
OWNER, CALLBACK = 0x80003cb3, 0x80003639
SIGNAL, SENSE = 0xd20b0868, 0xd20b0068
ASSERT = 0xfe54d084


def fresh(rom):
    r = Replay(rom)
    for addr, size, offset, length in ((0, 0x4000, 0xe9a0e8, 0x3cea),
                                       (0x80000000, 0xe000, 0xe9ddd4, 0xc94c)):
        r.cpu.mem_map(addr, size, UC_PROT_READ | UC_PROT_EXEC)
        r.cpu.mem_write(addr if not addr else addr+2048, rom[offset:offset+length])
    return r


def install(r, role, callback=True):
    for a in (0x4000, 0x5000, LINK, 0xb000, VECTOR, PORT, SIGNAL):
        page(r, a)
    for a, size in ((LINK, 80), (0xb058, 12), (CONTEXT, 68), (VECTOR+8*RX, 8)):
        r.cpu.mem_write(a, bytes(size))
    r.code = [*VECTOR_CODE, (0x80006070, 0x800061e6), (0x80008858, 0x800088c0),
              (0x80003cb2, 0x80003e0c), (0x80006d10, 0x80006d1a)]
    r.store(0x5490, CONTEXT)
    r.store(CONTEXT+12, CALLBACK if callback else 0)
    r.store(CONTEXT+16, ARG)
    r.store(LINK+28, OWNER)
    Replay.call(r, 0x80006071, (role,), None, DRIVER)
    out, sense = SIGNAL-16*role, SENSE-16*role
    v.require(r.load(LINK+60) == out and r.load(LINK+64) == sense
              and r.load(LINK+68) == (0x1000 if role else 0x100), "role paths")
    Replay.call(r, 0x80008891, (0, 0x800060bb), 0, (0x1d24, (RX,), 0))
    v.require(r.load(VECTOR+8*RX) == 0x80008859 and r.load(0xb060) == 0x800060bb
              and r.load(PORT+0x90) == 4, "receive installation")
    return out, sense


def receive(r, role, high, callback=True, packed=PACKED, result=0):
    out, sense = install(r, role, callback)
    events = []
    reads = 0

    def observe(cpu, access, addr, size, value, unused):
        nonlocal reads
        v.require(size == 4, "signal width")
        if addr == out:
            events.append(("write", value, reads))
        else:
            r.store(sense, int(reads < high) << 16)
            reads += 1

    def dispatch(arg, key, size, data):
        events.append(("dispatch", key, reads))
        return result

    hooks = [r.cpu.hook_add(kind, observe, begin=a, end=a)
             for kind, a in ((UC_HOOK_MEM_WRITE, out), (UC_HOOK_MEM_READ, sense))]
    r.store(PORT+0x48, packed)
    r.store(PORT+0x68, 0)
    r.store(out, 0)
    calls = [(0x8000702c, (62, 1, None, packed, 0), 0),
             (0x8000702c, (62, 1, None, PACKED), 0)]
    expected = [("write", FIRST, 0)]
    if high >= 31:
        calls.extend([(0x8000702c, (62, 6), 0), (ASSERT, (None, None, 0xce), 0)])
    else:
        calls.append((0x8000702c, (63, 1, None, 0, COMMAND), 0))
        expected.append(("write", SECOND, high+1))
        if callback:
            calls.append((CALLBACK-1, (ARG, COMMAND, 0, 0), dispatch))
            expected.append(("dispatch", COMMAND, high+1))
    try:
        Replay.call(r, r.load(VECTOR+8*RX), (0,), None, *calls)
    finally:
        for hook in hooks:
            r.cpu.hook_del(hook)
    v.require(reads == min(high+1, 31) and events == expected and not r.load(LINK)
              and r.load(out) == (FIRST if high >= 31 else SECOND), "receipt order")
    return reads


def exercise(r):
    for role in (0, 1):
        receive(r, role, 0)


def sweep(rom):
    for role in (0, 1):
        for high in (0, 1, 29, 30, 31):
            for callback in (False, True):
                reads = receive(fresh(rom), role, high, callback)
                print("PASS: receive", role, high, callback, "reads", reads)
        for flags in (0, 1, 2, 3):
            receive(fresh(rom), role, 0, packed=PACKED | (flags << 30), result=9)
            print("PASS: flags", role, flags, "application result 9")


if __name__ == "__main__":
    run("v660", exercise, [], "64 paired role checks on one received processor command")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
