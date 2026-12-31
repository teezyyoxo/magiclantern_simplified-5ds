# SPDX-License-Identifier: GPL-2.0-or-later
"""V451–460. Compare a serial abort echo with registered incoming property routes."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_abort_dispatch import (FIRST, GATE, RECORD, RX, SIGNAL, STAGES,
                                             TOKEN, TX_TABLE, deliver)
from test_startup_usb_abort_result import serial, unchanged
from test_startup_usb_report_owner import ACTION_KEY, FSM, PM_ENTRY
from test_startup_usb_report_queue import (COPY, LOG, PROPERTY, STAGE, TASK, UC_ARM_REG_LR,
                                           UC_ARM_REG_SP, copy, until)
from test_usb_replay import bundle, run, v, verify_v33

GROUP3, EXTENSION = 0xfe9fbf44, 0xa364
NOTICE, BODY, ANSWER = 0x10f000, 0x10f040, 0x10f100
EMPTY_KEY = 0xffffffff
ACK = (0xfe52a4cc, (1,), 0)
RELEASE = (0xfe52a552, (1,), 0)
HANDLERS = [(0xfe465ad6, 0xfe465af4), (0xfe34fb02, 0xfe34fc78), (0xfe34fd24, 0xfe34ff1a),
            (0xfe2e1350, 0xfe2e1406),
            (0xfe34d714, 0xfe34d8b2), (0xfe3500bc, 0xfe350176), (0xfe4661f4, 0xfe466226),
            (0xfe54b7d8, 0xfe54b7f4), (0xfe3f4448, 0xfe3f444c)]


def configure(r):
    r.code.extend(HANDLERS)
    # Reconstruct only the installed action owner. No extension rows or observers.
    hits = [(i, r.load(GROUP3+16*i+4)) for i in range(78)
            if r.load(GROUP3+16*i+4) in (2, 3)]
    v.require(hits == [(36, 2)] and r.load(GROUP3+36*16+8) == ACTION_KEY
              and r.load(r.load(0xa348)+36*4) == TOKEN, "group three dispatch table")
    r.store(EXTENSION, EXTENSION)
    r.store(EXTENSION+4, EXTENSION)
    for ptr in (0xa2cc, 0xa334, 0xa338, SIGNAL):
        r.store(ptr, 0)
    r.store(PROPERTY+28, EMPTY_KEY)
    r.store(TX_TABLE+4*r.load(RX+12), ANSWER)
    r.cpu.mem_write(ANSWER, bytes(32))


def message(r, kind, packet, size, *calls):
    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-36864)
    for reg, arg in zip(REGS, (PROPERTY, kind, packet, size)):
        r.cpu.reg_write(reg, arg)
    until(r, PM_ENTRY, STOP, *calls)
    result = r.cpu.reg_read(REGS[0])
    r.cpu.context_restore(saved)
    return result


def ack_steps(r):
    return [(COPY, (None, None, 3), copy(r)), (COPY, (ANSWER+5, None, 6), copy(r))]


def probe(r, stage, item, tracked):
    deliver(r, stage)
    serial(r, "complete")
    configure(r)
    r.code = [(a, b) for a, b in r.code if not a <= STAGE < b]
    r.store(PROPERTY+24, 1)
    r.store(BODY, 0x165)
    for i, arg in enumerate((3, item, BODY, 3, int(tracked))):
        r.store(NOTICE+4*i, arg)
    if item == 3:
        steps = [(LOG, (1, 22, None, 3, 3), 0)]
        if tracked:
            steps.extend(ack_steps(r))
        steps.extend([(0xfe3f4488, (FSM,), 0), (LOG, (1, 6), 0)])
    else:
        steps = [ACK, (STAGE, (TASK, PROPERTY, 5, 0, ACTION_KEY), 0)] if tracked else []
    result = message(r, 10, NOTICE, 20, *steps)
    check(r, item, tracked, result)
    if item == 2 and tracked:
        v.require(message(r, 5, 0, ACTION_KEY, (LOG, (1, 3, None, ACTION_KEY), 0), RELEASE) == FSM
                  and r.load(PROPERTY+28) == EMPTY_KEY and not r.load(RECORD+12)
                  and not r.load(SIGNAL), "tracked property retired locally")
    unchanged(r)


def check(r, item, tracked, result):
    registered = item == 2
    pending = registered and tracked
    ack = not registered and tracked
    v.require(not r.load(PROPERTY+24) and r.load(PROPERTY+8) == FSM
              and result == (FSM if registered else 0) and r.load(FIRST) == 29
              and r.load(PROPERTY+28) == (ACTION_KEY if pending else EMPTY_KEY)
              and r.load(RECORD+4) == (0x165 if registered else 0)
              and r.load(RECORD+12) == int(pending), "property routing")
    expected = bytes([1, 8, 8, 6, 0, 0, 3, 3, 0, 0]) if ack else bytes(10)
    v.require(bytes(r.cpu.mem_read(ANSWER+2, 10)) == expected
              and r.load(SIGNAL) == (0xc0003 if ack else 0)
              and r.load(GATE) == 1, "reply queued only for tracked lookup miss")


def exercise(r):
    probe(r, "header", 3, True)


def sweep(rom):
    for stage in STAGES:
        for item in (2, 3):
            for tracked in (False, True):
                probe(Replay(rom), stage, item, tracked)
                print("PASS: input", stage, item, int(tracked),
                      "stored" if item == 2 else "generic reply" if tracked else "unmapped")


if __name__ == "__main__":
    run("v460", exercise, [], "64 tracked group three echoes without USB resumption")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
