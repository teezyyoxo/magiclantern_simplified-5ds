# SPDX-License-Identifier: GPL-2.0-or-later
"""V1061–1070. Trace the local bulk receiver's two outbound control words."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE

from test_services import Replay
from test_startup_ipc_receive_signal import DRIVER, LINK, PORT, page
from test_startup_stage_peer_response import ACTION, CTX, FREE, JOB, RELEASE, SEND, TRACE, words
from test_startup_usb_manager_priority import kernel
from test_usb_replay import bundle, run, v, verify_v33

DATA, SLOT, NEXT = 0x40330000, 0x403d36b8, JOB+64
WRITE, BELL = PORT+20, 0xd40100a8
TAKE, REPORT = 0x8000700c, 0x80007024
FIRST, LAST = 0x0100fff3, 0x0100fff4
ACQUIRE = (0x80006fdc, (62,), 0)
ROUTES = {4: 0x80007fb9, 7: 0x80008095, 9: 0x800081a9}
CODE = [(0x80007fb8, 0x80008034), (0x80008094, 0x800080bc), (0x800081a8, 0x80008260),
        (0x800084e0, 0x8000850a), (0x80006cdc, 0x80006ce8), (0x80006360, 0x800063ce),
        (0x800066c8, 0x800066f6), (0x8000673e, 0x80006746), (0x800067d0, 0x8000680a),
        (0x80006252, 0x80006310), (0x800088ca, 0x80008908)]


def configure(r, role, direct):
    kernel(r)
    r.code.extend(CODE)
    for address in (LINK, PORT, BELL, CTX, SLOT, 0xb000):
        page(r, address)
    r.cpu.mem_write(LINK, bytes(80))
    r.cpu.mem_write(CTX, bytes(68))
    r.store(CTX+4, 0x120)
    r.store(CTX+8, 0x122)
    r.store(CTX+12, 0x80003639)
    r.store(CTX+16, 0x115100)
    r.store(0xb058, 1)
    r.store(PORT+32, 16)
    r.store(LINK+4, 100)
    r.store(LINK+8, 102)
    r.store(LINK+24, r.load(0x800040e8))
    r.store(LINK+48, 1-role)
    r.store(LINK+68, 0x1000 if role else 0x100)
    r.cpu.mem_write(JOB, words(0x100480a, 0x40340000, 4096, DATA, int(direct), 0x80003639, 3))
    v.require(r.load(LINK+24) == 0x800088cb, "transport writer")
    history = []

    def record(cpu, access, addr, size, value, data):
        v.require(size == 4, "control width")
        history.append((addr, value))

    for address in (WRITE, BELL):
        r.cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=address, end=address)
    return history


def send(control, fault):
    steps = [DRIVER, ACQUIRE, (TAKE, (100, 30000), 9 if fault == "owner" else 0)]
    if fault == "owner":
        return [*steps, (TRACE, (62, 6), 0), (REPORT, (None, None, 0x132), 0)]
    steps.extend([DRIVER, (TRACE, (62, 1, None, control), 0),
                  (TAKE, (102, 30000), 9 if fault == "completion" else 0)])
    if fault == "completion":
        steps.extend([(TRACE, (62, 6), 0), (REPORT, (None, None, 0x24c), 0)])
    return [*steps, (0x80007004, (100,), 0), (0x80006d06, (62,), 0)]


def trial(r, role, direct, fault, queued):
    history = configure(r, role, direct)

    def event(kind, *steps):
        entry = r.load(ACTION+kind*32+(role if kind == 4 else 2+role)*8+4)
        v.require(entry == ROUTES[kind], "receiver action")
        Replay.call(r, entry, (CTX, JOB), 0x122, *steps)

    event(4, (TRACE, (63, 5), 0), ACQUIRE, (0x80009180, (DATA, 4096), 0), *send(FIRST, "ok"))
    expected = [(WRITE, FIRST), (BELL, 0x1000 if role else 0x100)]
    v.require(history == expected and r.load(CTX+32) == JOB, "inbound record")
    if queued:
        v.require(r.load(ACTION+4*32+20+8*role) == 0x800084ed, "deferred receive row")
        Replay.call(r, 0x800084ed, (CTX, NEXT), 0x122, (0x80006ff4, (0x122,), 0),
                    (TRACE, (63, 38), 0))
        v.require(r.load(CTX+36) == NEXT and history == expected, "different queued record")
    event(7, (TRACE, (63, 1), 0), (0x800091d4, (DATA, 4096, 256), 0))
    v.require(history == expected, "no premature reply")
    calls = [(TRACE, (63, 5), 0)]
    if direct:
        calls.extend([RELEASE, (TRACE, (63, 2), 0), (0x80003638, (3, DATA, 4096), 0)])
    else:
        calls.extend([*send(LAST, fault), RELEASE, (0x80003638, (0x115100, 0x480a, DATA, 4096), 0)])
        if fault != "owner":
            expected.extend([(WRITE, LAST), (BELL, 0x1000 if role else 0x100)])
    calls.append((FREE, (JOB,), 0))
    if queued:
        calls.extend([(TRACE, (63, 38), 0), (SEND, (0x120, CTX, 4, NEXT, 28), 0)])
    event(9, *calls)
    v.require(history == expected and not r.load(CTX+32) and not r.load(CTX+36)
              and not r.load(LINK+56), "one record retired")
    return len(history)//2


def exercise(r):
    trial(r, 0, False, "ok", False)


if __name__ == "__main__":
    run("v1070", exercise, [], "64 receiver completions with two outbound control words")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for role in (0, 1):
        for queued in (False, True):
            for direct, fault in ((False, "ok"), (False, "owner"), (False, "completion"), (True, "ok")):
                count = trial(Replay(rom), role, direct, fault, queued)
                print("PASS: reply", role, queued, direct, fault, count)
