# SPDX-License-Identifier: GPL-2.0-or-later
"""V811–820. Wake a waiting sequencer and run stage one into two real queues."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_services import REGS, Replay
from test_startup_resource_power_clock import (MSG, PICK, RESOURCE, SWITCH, UC_ARM_REG_SP,
                                               consume, queue, words)
from test_startup_services import ALLOC, COPY, FM, FM_TASK, LOG, PM, PM_TASK, STAGE, Ordered
from test_startup_stage_consumer import (COMPLETE, CONSUMER, CURRENT, FILE, SEQ, append, begin,
                                         bulk, page, pulse, seed, setup, until)
from test_usb_replay import bundle, run, v, verify_v33

PM_BOX, FILE_BOX, ENVELOPES, REG = 0x333000, 0x333100, 0x333200, 0x334000
MASK, BUILDER = 0x106080, 0xfe49d088
RETURN = 0xfe27d9e4


def block(r, inbox):
    until(r, 0xfe0fceef, SWITCH)
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    lr = r.cpu.reg_read(bulk.UC_ARM_REG_LR)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(inbox) == CONSUMER
              and r.load(inbox+12) == 1 and r.load(inbox+16) == 10, "sequencer waiting")
    until(r, SWITCH+1, RETURN)
    v.require(r.load(CONSUMER+80) == sp-64 and r.load(sp-12) == lr, "saved stage frame")
    return lr-1, sp


def park(r, inbox):
    frame = seed(r, inbox, True)
    append(r, CONSUMER, 25)
    Replay.call(r, PICK, (), CONSUMER)
    r.store(CURRENT, CONSUMER)
    r.cpu.context_restore(frame)
    return block(r, inbox)


class Services:
    manager_addr = PM

    def __init__(self, r):
        self.cpu = r.cpu

    def copy(self, dst, src, length):
        self.cpu.mem_write(dst, bytes(self.cpu.mem_read(src, length)))
        return dst

    zero = Ordered.zero

    def register(self, index, count):
        ptr = REG+256*index
        size = 16+4*count
        return [(ALLOC, (size,), ptr), (COPY, (ptr+16, None, 4*count), self.copy),
                (STAGE, (PM_TASK, PM, 3, ptr, size), 0)]


def file_services(r, prior, gates):
    for ptr in (PM_BOX, REG, FM, PM):
        page(r, ptr)
    r.cpu.mem_write(0x4908, bytes(r.cpu.mem_read(0xfeeab028, 0x94)))
    # The menu fixture has already used FileMgr. Reproduce a cold first registration.
    r.store(0x50b0, r.load(0xfeeaa720+0x50b0-0x4000))
    v.require(not r.load(0x50b0), "FileMgr initial pointer")
    r.store(0x511c, PM)
    r.store(PM+4, PM_BOX)
    r.store(0x4544, int(prior))
    r.store(0x4560, gates & 1)
    r.store(0x4564, gates >> 1)
    r.store(0x46bc, 14)
    base = r.load(0x5d50)+12*44
    for i, task in enumerate((PM_BOX, FILE_BOX)):
        r.store(task, r.load(0x35b8))
        r.store(task+8, 1)
        r.store(task+16, 0x2001a+2*i)
        queue(r, base+44*i, 10, task+64)
    r.code.extend([(FILE, 0xfe0f0aea), (0xfe0f2d3c, 0xfe0f2d74), (0xfe0f2a20, 0xfe0f2a26),
                   (0xfe5a7e04, 0xfe5a7fa4), (0xfe5a7fe8, 0xfe5a8058),
                   (0xfe465c12, 0xfe465c76), (0xfe465a94, 0xfe465ab8)])
    calls, messages = [], []
    for addr, args, result in Ordered.file_setup(Services(r)):
        if addr in (0xfe3f4440, 0xfe3f4448):
            continue
        if addr == STAGE:
            ptr = ENVELOPES+16*len(messages)
            calls.append((0x10ea, (16,), ptr))
            messages.append((ptr, args[1:]))
            if len(messages) == 1 and prior:
                calls.extend([(LOG, (0, 2), 0), (LOG, (0, 3), 0)])
        elif addr == LOG and args[0] == 0 and gates == 3:
            if args[1] == 2:
                calls.append((LOG, (0x8b, 6), 0))
        else:
            calls.append((addr, args, FILE_BOX if result == FM_TASK else result))
    return calls, messages, base


def deliver(r, state, frame, prior=False, gates=0):
    q, worker, visits, inbox = state[:4]
    steps = consume(MSG)
    steps[2:2] = state[-1]
    until(r, worker[0]+1, SWITCH, *steps)
    v.require(r.load(CURRENT) == CONSUMER and r.load(q) == RESOURCE
              and visits == [RESOURCE]*2 and not r.load(inbox) and r.load(inbox+16) == 10
              and not r.load(SEQ+32), "worker yielded to direct recipient")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "restored sequencer")
    until(r, frame[0]+1, FILE, (LOG, (0, 5, None, None, 1), 0))
    v.require(r.load(SEQ+28) == 2 and r.load(SEQ+32) == MASK, "selected file stage")
    calls, messages, base = file_services(r, prior, gates)
    until(r, FILE+1, 0xfe0fceee, *calls)
    pending = MASK ^ (0x100000 if prior else 0) ^ (0x4000 if gates != 3 else 0)
    v.require(r.load(SEQ+32) == pending and r.load(0x50b0) == FM and r.load(FM+4) == FILE_BOX
              and r.load(FM+60) == COMPLETE and r.load(FM+64) == 0x80, "file callback")
    for index, (ptr, args) in enumerate(messages):
        box = PM_BOX if index < 4 else FILE_BOX
        pos = index if index < 4 else index-4
        v.require(r.load(box+64+pos*4) == ptr and r.cpu.mem_read(ptr, 16) == words(*args),
                  "distinct inbox and envelope")
    v.require(len(messages) == 6 and r.load(base+16) >> 16 == 4 and r.load(base+60) >> 16 == 2,
              "four registrations and two file messages")
    return block(r, inbox)


def trial(r, status, prior, gates):
    setup(r)
    seen = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: seen.append(True), begin=BUILDER, end=BUILDER)
    state = begin(r, False, 48, status)
    frame = park(r, state[3])
    for ms in range(10, 221, 10):
        wake = ms == 110
        pulse(r, ms, state[1] if wake else None, post=wake)
        if wake:
            deliver(r, state, frame, prior, gates)
    v.require(not seen and r.load(state[3]) == CONSUMER and r.load(SEQ+28) == 2,
              "no driver submission during stage one")
    return r.load(SEQ+32)


def exercise(r):
    trial(r, 1, False, 0)


def sweep(rom):
    for status in (1, 2):
        for prior in (False, True):
            for gates in range(4):
                pending = trial(Replay(rom), status, prior, gates)
                print("PASS: handoff", status, prior, gates, hex(pending))


if __name__ == "__main__":
    run("v820", exercise, [], "64 direct sequencer wakes and six queued service messages per wake")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
