# SPDX-License-Identifier: GPL-2.0-or-later
"""V1031–1040. Deliver the peer control through the receive vector on the resource clock."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

import test_startup_stage_peer_clock as clock
from test_startup_ipc_receive_signal import (ASSERT, DRIVER, FIRST, LINK, OWNER, PORT, RX, SECOND,
                                             SENSE, SIGNAL, VECTOR, VECTOR_CODE, page)
from test_startup_stage_peer_response import CTX, INFO, JOB, TRACE
from test_usb_replay import bundle, run, v, verify_v33

PACKED = 0x0100fff4


def install(r, role):
    for address in (LINK, VECTOR, PORT, SIGNAL):
        page(r, address)
    v.require(r.load(0x5490) == CTX and r.load(CTX+28) == JOB, "live IPC job")
    r.code.extend([*VECTOR_CODE, (0x80006070, 0x800061e6), (0x80008858, 0x800088c0),
                   (0x80006d10, 0x80006d1a)])
    r.store(LINK+28, OWNER)
    clock.Replay.call(r, 0x80006071, (role,), None, DRIVER)
    out, sense = SIGNAL-16*role, SENSE-16*role
    v.require(r.load(LINK+60) == out and r.load(LINK+64) == sense, "selected signal pair")
    clock.Replay.call(r, 0x80008891, (0, 0x800060bb), 0, (0x1d24, (RX,), 0))
    v.require(r.load(VECTOR+8*RX) == 0x80008859 and r.load(0xb060) == 0x800060bb,
              "line registration")
    return out, sense


def receive(r, ports, high):
    out, sense = ports
    writes = []
    reads = 0

    def poll(*args):
        nonlocal reads
        r.store(sense, int(reads < high) << 16)
        reads += 1

    def write(cpu, access, addr, size, value, data):
        writes.append((value, reads))

    r.store(PORT+0x48, PACKED)
    r.store(PORT+0x68, 0)
    hooks = [r.cpu.hook_add(kind, fn, begin=a, end=a) for kind, fn, a in
             ((UC_HOOK_MEM_WRITE, write, out), (UC_HOOK_MEM_READ, poll, sense))]
    calls = [DRIVER, DRIVER]
    if high == 31:
        calls.extend([(TRACE, (62, 6), 0), (ASSERT, (None, None, 0xce), 0)])
    else:
        calls.extend([INFO, (TRACE, (0x3f, 5), 0)])
    try:
        clock.Replay.call(r, r.load(VECTOR+8*RX), (0,), None, *calls)
    finally:
        for hook in hooks:
            r.cpu.hook_del(hook)
    expected = [(FIRST, 0)] if high == 31 else [(FIRST, 0), (SECOND, high+1)]
    v.require(reads == min(high+1, 31) and writes == expected, "signal handshake")
    return reads


def timed(r, role, high, ms, late):
    visits = []

    def deliver(machine):
        ports = install(machine, role)
        visits.append(receive(machine, ports, high))

    with patch.object(clock, "notify", deliver):
        mask = clock.trial(r, 1, ms, late)
    v.require(mask == 0x2080 and visits == [high+1], "peer contribution")
    return mask


def missed(r, role, retry):
    history = []
    ports = []
    pulse = clock.pulse

    def tick(machine, ms, *args, **kwargs):
        pulse(machine, ms, *args, **kwargs)
        if ms != 100:
            return
        saved = machine.cpu.context_save()
        v.require(not machine.load(clock.CURRENT+4), "outside receive interrupt")
        machine.store(clock.CURRENT+4, 1)
        ports.append(install(machine, role))
        history.append(receive(machine, ports[0], 31))
        machine.store(clock.CURRENT+4, 0)
        machine.cpu.context_restore(saved)
        clock.blocked(machine)

    def second(machine):
        history.append(receive(machine, ports[0], 0))

    with patch.object(clock, "pulse", tick), patch.object(clock, "notify", second):
        mask = clock.trial(r, 1, retry, retry == 110)
    v.require(history == ([31] if retry is None else [31, 1]), "explicit second word")
    return mask


if __name__ == "__main__":
    run("v1040", clock.exercise, [], "64 file queue checks before receive timing comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for role in (0, 1):
        for high in (0, 30):
            for ms, late in ((0, False), (100, False), (110, False), (110, True),
                             (120, False), (330, False)):
                mask = timed(clock.Replay(rom), role, high, ms, late)
                print("PASS: vector", role, high, ms, late, hex(mask))
        for retry in (None, 110, 120, 330):
            mask = missed(clock.Replay(rom), role, retry)
            print("PASS: second", role, retry, hex(mask))
