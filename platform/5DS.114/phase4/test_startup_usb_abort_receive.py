# SPDX-License-Identifier: GPL-2.0-or-later
"""V461–470. Receive test frames through the serial handlers and wake the property task."""
from pathlib import Path
import sys

from test_receiver import BUFFERS, LISTENER, MIRROR
from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_abort_input import (ACK, ACTION_KEY, COPY, EMPTY_KEY, FSM, LOG,
                                          PM_ENTRY, PROPERTY, RELEASE, RX, SIGNAL, STAGES,
                                          UC_ARM_REG_LR, UC_ARM_REG_SP, ack_steps, check, configure,
                                          copy, deliver, serial, unchanged, until)
from test_startup_usb_abort_result import (BUSY, CURRENT, END, GO, IDLE, IN, LEVEL, MAIL, MREQ,
                                           OUT, SIO3, START, THREAD, port)
from test_startup_usb_report_owner import RETURN
from test_startup_usb_report_queue import (CAPACITY, DROP, NEW, RX_LIMIT, SLOT, SWITCH, service, words)
from test_usb_replay import bundle, run, v, verify_v33

DATA, ENVELOPE = 0x110000, SLOT+32
POOL = 0x111000


def receiver(r, slot):
    configure(r)
    r.code.extend([(0xfe54b804, 0xfe54b818), (0xfe465b5a, 0xfe465b5e)])
    r.store(LISTENER, r.load(0xfe54b9b4))
    r.store(RX+40, r.load(0xfe54b940))
    r.store(RX+4, slot)
    r.store(BUFFERS+4*slot, DATA)
    r.store(PROPERTY+16, POOL)
    r.store(PROPERTY+20, slot)
    r.store(PROPERTY+24, 0)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-36864)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 0xfe465d3f)
    r.cpu.reg_write(REGS[1], 0)
    until(r, 0xfe54b805, STOP)
    v.require(r.load(LISTENER) == 0xfe465d3f and r.load(RX+40) == 0xfe54b553, "listener installed")


def receive(r, group, item, body, flag, slot=0):
    receiver(r, slot)
    packet = POOL+20*slot
    inner = bytes((4+len(body), group, item))+body+bytes([flag])
    frame = bytes([(len(inner)+2) & ~1])+inner+bytes(int(len(inner) % 2 == 0))
    v.require(len(frame) == frame[0] and r.load(MAIL) == THREAD, "initial wait")
    r.store(CURRENT+4, 1)
    r.store(LEVEL, 65536)
    v.require(port(r, MREQ) == [(OUT, 0), (GO, 1)], "receive clock")
    for i in range(0, len(frame), 2):
        final = i+2 == len(frame)
        calls = [START] if i == 0 else []
        if final:
            calls.extend([(COPY, (MIRROR, DATA+4, len(frame)), copy(r)), (NEW, (16,), ENVELOPE), END])
        r.store(GO, 0)
        r.store(IN, int.from_bytes(frame[i:i+2], "big"))
        writes = port(r, SIO3, *calls)
        v.require(writes == [(BUSY, 0)]+([] if final else [(OUT, 0), (GO, 1)])
                  and r.load(MAIL) == (0 if final else THREAD) and r.load(CURRENT) == IDLE,
                  "delivery only on final word")
    r.store(CURRENT+4, 0)
    r.store(LEVEL, 0)
    v.require(bytes(r.cpu.mem_read(MIRROR, len(frame))) == frame
              and words(r, packet, 5) == (group, item, DATA+8, len(body)+1, flag)
              and words(r, ENVELOPE) == (PROPERTY, 10, packet, 20)
              and r.load(MAIL+16) == CAPACITY and r.load(PROPERTY+24) == 1
              and r.load(PROPERTY+20) == r.load(RX+4) == (slot+1) % 80, "direct handoff")
    return packet


def wake(r, saved, packet, alarm, at=15002):
    service(r, at, THREAD, alarm)
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), PM_ENTRY-1, (DROP, (ENVELOPE,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PROPERTY, 10, packet, 20),
              "decoded incoming envelope")


def consume(r, group, item, flag):
    steps = []
    if group == 3 and item == 2:
        if flag:
            steps.extend([ACK, (NEW, (16,), ENVELOPE+16)])
    else:
        steps.append((LOG, (1, 22, None, group, item), 0))
        if flag:
            steps.extend(ack_steps(r))
        steps.extend([(0xfe3f4488, (FSM,), 0), (LOG, (1, 6), 0)])
    until(r, PM_ENTRY, RETURN, *steps)
    if group == 3:
        check(r, item, flag, r.cpu.reg_read(REGS[0]))
    else:
        v.require(not r.load(SIGNAL) and not r.load(PROPERTY+24), "unmapped response")
    if item == 2 and flag:
        v.require(words(r, ENVELOPE+16) == (PROPERTY, 5, 0, ACTION_KEY)
                  and r.load(MAIL+16) == CAPACITY+65536, "locally queued acknowledgment")
        until(r, RETURN+1, PM_ENTRY-1, (DROP, (ENVELOPE+16,), 0))
        until(r, PM_ENTRY, RETURN, (LOG, (1, 3, None, ACTION_KEY), 0), RELEASE)
    until(r, RETURN+1, SWITCH)
    unchanged(r)
    v.require(r.load(PROPERTY+28) == EMPTY_KEY and r.load(MAIL+16) == CAPACITY, "receiver idle")
    return r.cpu.context_save()


PROFILES = {"echo": (3, 3, bytes([101, 1]), 0),
            "tracked": (3, 3, bytes([101, 1]), 1),
            "update": (3, 2, bytes([101, 1]), 1),
            "ack": (0, 0, bytes([3, 3]), 0)}


def inbound(r, saved, name, alarm, slot=0):
    group, item, data, flag = PROFILES[name]
    packet = receive(r, group, item, data, flag, slot)
    wake(r, saved, packet, alarm)
    return consume(r, group, item, flag)


def replay(r, stage, name, slot=0):
    saved = deliver(r, stage)
    serial(r, "complete")
    inbound(r, saved, name, RX_LIMIT if stage == "receive" else None, slot)


def exercise(r):
    replay(r, "receive", "update", 79)


def sweep(rom):
    for stage in STAGES:
        for name in PROFILES:
            for slot in (0, 79):
                replay(Replay(rom), stage, name, slot)
                print("PASS: receive", stage, name, "slot", slot, "worker parked")


if __name__ == "__main__":
    run("v470", exercise, [], "64 serial inputs with direct property wake and local acknowledgment")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
