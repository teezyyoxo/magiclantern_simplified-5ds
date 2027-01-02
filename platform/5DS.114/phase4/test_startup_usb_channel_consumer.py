# SPDX-License-Identifier: GPL-2.0-or-later
"""V1350. Run event 2 through the responder state machine and client mailbox."""
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

import test_startup_usb_channel_finish as finish
import test_startup_usb_peer_window as peer
import test_startup_usb_responder_table as responder
import test_startup_usb_window_recovery as recovery
from test_services import REGS, Replay, STOP
from test_startup_usb_channel_finish import (DATA, MAIL, PAYLOAD, Q, READ, ROOT, SERVICE,
                                              TASK, WRITE, construct, irq, rx)
from test_startup_usb_handoff_timing import DECODE, release
from test_usb_replay import bundle, v, verify_v33

FSM, MESSAGE = ROOT+0x1a00, ROOT+0x1b00
TRANSPORT, WORK = ROOT+0x1c00, ROOT+0x1d00
CLEAR, COPY = 0xfe3f4518, 0xfe3f4528
TRACE = (irq.LOG, (50, 1), 0)


def native(r):
    steps = construct(r)
    r.code.extend([(0xfe306238, 0xfe30627a), (0xfe326fee, 0xfe326ffe),
                   (0xfe5727c6, 0xfe57289e), (0xfe306356, 0xfe3063c4),
                   (0xfe571d9e, 0xfe571dfa), (0x2338, 0x23f8), (0x2444, 0x2458), (0xfe3f44b8, 0xfe3f44bc),
                   (0xfe3f4420, 0xfe3f4424), (0xfe326fce, 0xfe326fde),
                   (0xfe32849e, 0xfe328516), (0xfe3281dc, 0xfe3281e0),
                   (0xfe3274b2, 0xfe327508), (0xfe5720a2, 0xfe5720c0),
                   (0xfe571aa4, 0xfe571aa8), (0xfe572e82, 0xfe572f0c),
                   (0xfe571e4c, 0xfe571e94), (0xfe572094, 0xfe5720a2)])
    index = next(i for i, entry in enumerate(steps) if entry[0] == 0xfe306238)
    steps[index:index+1] = [(irq.ALLOC, (136,), TRANSPORT),
                            (0xfe3f44e8, (TRANSPORT, 0xfea2bd1c, 136), rx.copy(r)),
                            (0xfe3f4368, (None, 0), 210), (0xfe3f43f8, (None, 1), 212)]
    return [(0x10ea, (32,), FSM) if pc == 0xfe3f44b8 else (pc, args, result)
            for pc, args, result in steps if pc != 0xfe326fce]


def prepare(r, data, status):
    size = len(data)
    original = rx.ack.pair
    frames = []

    def capture(*args):
        client, packets = original(*args)
        frames.append(client)
        return client, packets

    with patch.object(rx, "channels", native), patch.object(rx.ack, "pair", capture):
        t = rx.start(r, size, 0, "after")
    v.require(r.load(SERVICE+8) == FSM and r.load(FSM+16) == 0xfea2be98
              and r.load(ROOT+0xccc) == 0xfe5720a3 and not r.load(FSM+28), "initial dispatch")
    rounded = rx.request(t, size, 0, size)
    r.cpu.mem_write(DATA, data)
    v.require(not any(r.cpu.mem_read(ROOT+8, size)), "clear destination before transfer")
    rx.complete(r, rounded, status)
    pc = 0xfe49e4fd
    calls = []
    if not status:
        t.access(pc, 0xfe49e50a, READ, 24, 0, 0)
        t.access(0xfe49e50b, 0xfe49e526, WRITE, 13, 0, 0)
        pc = 0xfe49e527
        calls.append((COPY, (ROOT+8, DATA, size), rx.copy(r)))
    t.access(pc, 0xfe49e6f6, READ, 24, 0, 0, *calls)
    irq.until(r, 0xfe49e6f7, irq.NEXT, (irq.ALLOC, (24,), PAYLOAD), (0xfe3f4510, (16,), MAIL))
    v.require(r.load(PAYLOAD) == ROOT and r.load(PAYLOAD+4) == size and r.load(Q+16) == 0x10064
              and r.cpu.mem_read(ROOT+8, size) == (bytes(size) if status else data), "event payload")
    return frames[0]


def trial(r, count, status, stamp):
    size = 12+4*count
    operation = 0x1001 if not count else 0x1005
    parameter = 0x10001 if count else 0
    data = struct.pack("<IHHI", size, 1, operation, stamp)+struct.pack("<I", parameter)[:4*count]
    client = prepare(r, data, status)
    worker = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, ROOT+0x2ff0)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], TASK)
    irq.until(r, 0xfe4643c3, 0xfe32849e, (irq.FREE, (MAIL,), 0))
    v.require([r.cpu.reg_read(k) for k in REGS[:2]] == [SERVICE, PAYLOAD], "event two")

    def clear(dest, length):
        r.cpu.mem_write(dest, bytes(length))
        return dest

    if status:
        steps = [(irq.LOG, (50, 3), 0), (CLEAR, (ROOT+0x408, 36), clear)]
    else:
        chunk = (COPY, (None, None, 4), rx.copy(r))
        steps = [(CLEAR, (None, 32), clear), chunk, chunk]
        if count:
            steps.append((0xfe3f3dec, (None, None, 4), rx.copy(r)))
        steps.extend([TRACE, (0xfe326180, (82,), MESSAGE),
                      (0xfe3f44e8, (MESSAGE, None, 36), rx.copy(r)), TRACE])
    irq.until(r, 0xfe32849f, 0xfe4643f2, *steps, (irq.FREE, (PAYLOAD,), 0))
    v.require(r.load(FSM+28) == 4 and r.load(Q+16) == 100 and r.load(irq.DONE+8) == 1,
              "event released with USB signal still pending")
    r.cpu.context_restore(worker)
    if status:
        v.require(r.load(irq.Q) == irq.CLIENT and not r.load(MESSAGE), "client still waiting")
        rx.ack.idle(r)
        return 0
    words = [7, operation, 0, stamp, parameter]
    v.require(not r.load(irq.Q) and [r.load(MESSAGE+i) for i in range(0, 20, 4)] == words,
              "client packet")
    irq.until(r, irq.NEXT+1, irq.SWITCH)
    v.require(r.load(irq.CURRENT) == irq.CLIENT and r.load(irq.QUEUE) == irq.WORKER,
              "client selected")
    r.cpu.context_restore(client)
    irq.until(r, r.cpu.reg_read(UC_ARM_REG_LR), DECODE, *release(r, MESSAGE))
    base = r.cpu.reg_read(UC_ARM_REG_SP)+96
    v.require([r.load(base+i) for i in range(0, 20, 4)] == words and r.load(MESSAGE) == 0xa5a5a5a5,
              "copied record at decode")
    services = (0xfe3f44e0, 0xfe3f43c8, 0xfe3f4480)
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in services)]
    irq.until(r, DECODE+1, 0xfe2bcef8, (0xfe3f44e0, (212, 0), 0),
              (0xfe3f43c8, (210, 12), 0), (0xfe3f4480, (212,), 0),
              (irq.LOG, (50, 1, None, operation, stamp), 0),
              (irq.ALLOC, (672,), WORK), (CLEAR, (WORK, 672), clear),
              (0xfe3f44e8, (None, base+16, 20), rx.copy(r)))
    v.require([r.cpu.reg_read(k) for k in REGS] == [0x300b4, operation, 0, stamp]
              and r.load(r.cpu.reg_read(UC_ARM_REG_SP)) == parameter
              and r.load(TRANSPORT+112) == stamp and r.load(TRANSPORT+124) == 1
              and r.load(0x300b4) == TRANSPORT and r.load(0x9fe0) == stamp
              and r.load(irq.DONE+8) == 1, "transport and operation handoff")
    return r.load(base)


def controls(rom):
    """Check that the replay rejects five inconsistent service observations."""
    def reject(tag, expected, probe):
        try:
            probe(Replay(rom))
        except ValueError as error:
            v.require(str(error) == expected, f"unexpected failure during {tag}")
        else:
            raise AssertionError(f"accepted {tag}")
        print("PASS: rejected", tag)

    def empty_table(r):
        def factory(machine):
            def skip(dest, source, length):
                v.require(source == responder.ROW and length == 32, "table copy")
                machine.cpu.mem_write(dest, bytes(length))
                return dest
            return skip
        with patch.object(responder, "copy", factory):
            responder.trial(r, 0, 2, False)

    def wrong_length(r):
        # Both lengths round to 64. The original count must still be checked.
        t = rx.start(r, 63, 0, "after")
        rx.request(t, 64, 0, 63)

    def lost_copy(r):
        t = finish.begin(r, 63, 0)
        with patch.object(rx, "copy", lambda machine: lambda dest, src, length: dest):
            finish.finish(t, 63, 0, False, 0)

    def absent_update(r):
        read = peer.sample

        def clear(t, packet, value, misses):
            return read(t, packet, 0, misses)

        with patch.object(peer, "sample", clear):
            peer.trial(r, 0, 1, 0, [10], 0)

    def omitted_vector(r):
        with patch.object(recovery.power, "vector", lambda machine: None):
            recovery.trial(r, "header", "late", (1, 13), 1)

    reject("table", f"{responder.ADD+1} dispatch", empty_table)
    reject("length", "mode zero transfer", wrong_length)
    reject("copy", "payload and completion flags", lost_copy)
    reject("update", "reply sample timing", absent_update)
    reject("interrupt", "processor returned to same task", omitted_vector)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected V33 directory and ROM1 path")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for count in (0, 1):
        for status in (0, 7):
            for stamp in (0, 11, 101):
                print("PASS: consumer", count, status, stamp, trial(Replay(rom), count, status, stamp))
    controls(rom)
