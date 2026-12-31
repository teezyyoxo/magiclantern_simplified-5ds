# SPDX-License-Identifier: GPL-2.0-or-later
"""V421–430. Dispatch the abort property and measure serial queue ownership."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R4
from test_receiver import RX
from test_receiver_reply import GATE, TX_TABLE
from test_startup_usb_report_owner import (ACTION, ACTION_KEY, ALLOC, CAPACITY, COPY, CURRENT,
                                           FIRST, FREE, FSM, MAIL, MANAGER, PM_ENTRY, REGS, RETURN,
                                           STACK, STAGES, THREAD, UC_ARM_REG_SP, Replay, copy,
                                           route, suspended, until, words)
from test_startup_usb_report_queue import IDLE, LOG, SWITCH
from test_usb_replay import bundle, run, v, verify_v33

RECORD, TOKEN, INDEX, BUFFER, SIGNAL = (0x10e400+256*i for i in range(5))
FRAME = bytes([1, 8, 8, 6, 3, 3, 0x65, 1, 0, 0])


def action_owner(r):
    frame = r.cpu.context_save()
    r.store(0xa348, INDEX)
    r.cpu.reg_write(UC_ARM_REG_R4, 0xa33c)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-28672)
    until(r, 0xfe2df2df, 0xfe2df302, (ALLOC, (36,), RECORD),
          (COPY, (RECORD+4, 0xfe9fc190, 4), copy(r)), (ALLOC, (24,), TOKEN))
    v.require(r.load(INDEX+0x90) == r.load(RECORD+24) == TOKEN and r.load(RECORD) == ACTION_KEY
              and r.load(TOKEN+12) == 0xfe2de0fd, "abort action owner")
    r.cpu.context_restore(frame)


def transmit(r, profile="ready", slot=0):
    r.code.extend([(0xfe2df2de, 0xfe2df302), (0xfe2de0fc, 0xfe2de126),
                   (0xfe54b73c, 0xfe54b78c), (0xfe323c46, 0xfe323cae),
                   (0xfe3f4440, 0xfe3f4444), (0x186e, 0x1876),
                   (0x1ada, 0x1aee), (0xfe333994, 0xfe3339b8), (0xfe3f3daa, 0xfe3f3db4)])
    if profile != "absent":
        action_owner(r)
    enabled = profile != "disabled"
    sent = profile == "ready"
    r.store(GATE, int(enabled))
    r.store(GATE-4, int(profile == "inhibited"))
    r.store(RX+12, slot)
    r.store(RX+16, slot)
    r.store(RX+44, SIGNAL)
    r.store(TX_TABLE+4*slot, BUFFER)
    r.store(SIGNAL, 0)
    r.cpu.mem_write(BUFFER, bytes(64))
    steps = []
    if profile == "absent":
        steps.append((LOG, (1, 3, None, ACTION_KEY), 0))
    elif profile != "inhibited":
        steps.append((COPY, (None, None, 3), copy(r)))
    if sent:
        steps.append((COPY, (BUFFER+5, None, 6), copy(r)))
    until(r, PM_ENTRY, RETURN, *steps, (FREE, (ACTION,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == FSM and r.load(FIRST) == 29
              and bytes(r.cpu.mem_read(BUFFER+2, 10)) == (FRAME if sent else bytes(10))
              and r.load(SIGNAL) == (0xc0003 if sent else 0)
              and r.load(RX+12) == (slot+int(sent)) % 50 and r.load(RX+16) == slot,
              "serial sender state")
    until(r, RETURN+1, SWITCH)
    v.require(suspended(r, MANAGER) and r.load(CURRENT) == IDLE and r.load(MAIL) == THREAD
              and r.load(MAIL+16) == CAPACITY, "property worker parked")
    return r.cpu.context_save()


def deliver(r, stage, profile="ready", slot=0):
    route(r, stage, "installed")
    return transmit(r, profile, slot)


def exercise(r):
    deliver(r, "last", slot=49)


def sweep(rom):
    for stage in STAGES:
        for profile in ("ready", "disabled", "inhibited", "absent"):
            for slot in (0, 49):
                r = Replay(rom)
                deliver(r, stage, profile, slot)
                print("PASS: action", stage, profile, "slot", slot, "write cursor", r.load(RX+12))


if __name__ == "__main__":
    run("v430", exercise, [], "64 abort actions through the sender with serial ring wrap")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
