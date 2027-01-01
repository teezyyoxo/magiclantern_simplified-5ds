# SPDX-License-Identifier: GPL-2.0-or-later
"""V901–910. Follow 0x480A through its send record and 0xFFF4 rendezvous."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R5, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP, Replay
from test_startup_request import SYNC
from test_startup_stage_consumer import AGAIN, append
from test_startup_stage_file_completion import MATCH
from test_startup_stage_service_fifo import (CURRENT, LOG, PICK, SEQ, SWITCH, bulk, install, page, start,
                                              trial as transport, until, words)
from test_usb_replay import bundle, run, v, verify_v33

CTX, DESC, JOB, SEM, THREAD = (0x341000+256*i for i in range(5))
SOURCE, LENGTH = 0x40330000, 4096
TRACE, ALLOC, SEND, FREE = 0x8000702c, 0x80009354, 0x80006fec, 0x80009380
DONE, CALL, FINISHED = 0x80003cb3, 0xfe0efcf9, 0x800080bd
INFO = (TRACE, (0x3f, 1), 0)
RELEASE = (0x80006fc4, (0x3e,), 0)
ACTION = 0x8000cd28
FLAG = 0x4544


def submit(r, accepted=True):
    # Use a modeled provider and queue allocation. Keep the caller, builder
    # and the original 48-byte record intact up to the transmit service.
    for addr in (CTX, SOURCE, 0xb000):
        page(r, addr)
    r.store(0x5490, CTX)
    r.store(0x46b4, 1)
    r.store(0x5d38, SEM)
    r.cpu.mem_write(SEM, words(0, 0, 0, 1, 0, 0))
    r.store(CTX+4, 0x120)
    r.store(CTX+8, 0x122)
    r.store(CTX+20, 2)
    for head in (CTX+40, CTX+48):
        r.cpu.mem_write(head, words(head, head))
    r.store(DESC+24, SOURCE)
    r.store(SOURCE+4, LENGTH)
    r.code.extend([*SYNC, (0xfe0f0054, 0xfe0f005c), (0xfe0f0364, 0xfe0f039a),
                   (0xfe46cdf0, 0xfe46cdfe), (0xfe3f4278, 0xfe3f427c),
                   (0x8000351e, 0x80003568), (0x8000442e, 0x800044cc),
                   (0x80003e6a, 0x80003e6c), (0x80003c6a, 0x80003c6e),
                   (0x80003cb0, 0x80003e0c), (0x80007ef0, 0x80007f60),
                   (0x800080bc, 0x800081a8), (0x80006d38, 0x80006d42),
                   (0x8000700c, 0x80007010), (CALL-1, 0xfe0efd1e),
                   (0xfe3f3daa, 0xfe3f3db4)])
    calls = [(TRACE, (0x40, 1, None, 0x480a), 0), (TRACE, (0x3f, 2), 0),
             (ALLOC, (48,), JOB if accepted else 0)]
    if accepted:
        calls.append((SEND, (0x120, CTX, 1, JOB, 0), 0))
    else:
        calls.append((LOG, (0x8b, 6, None, 5, 0x2f1), 0))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-256)
    r.cpu.reg_write(UC_ARM_REG_R5, DESC)
    until(r, 0xfe0f0055, 0xfe0f0396, *calls)
    if accepted:
        v.require(r.cpu.mem_read(JOB, 28) == words(0x100480a, SOURCE, LENGTH, 0, 0, CALL, 0),
                  "original request and callback")
        entry = r.load(ACTION+32+4)
        v.require(entry == 0x80007ef1, "IPC event one")
        Replay.call(r, entry, (CTX, JOB), 0x122, INFO, (0x80006fdc, (0x3e,), 0),
                    (SEND, (0x120, CTX, 3, JOB, 48), 0))
        v.require(r.load(CTX+28) == JOB and r.load(CTX+40) == JOB+28, "active job")


def notify(r):
    Replay.call(r, DONE, (0xfff4, 0, 0), None, INFO, (TRACE, (0x3f, 5), 0))


def finish(r, when, early):
    # Event 8 is supplied after the modeled transfer. Rows 1 and 3 route
    # it to the same completion handler. The other two have no handler.
    v.require([r.load(ACTION+8*32+8*i+4) for i in range(4)] == [0, FINISHED, 0, FINISHED],
              "send completion rows")
    if when == "credit":
        notify(r)
        v.require(r.load(SEM+8) == 1 and r.load(FLAG) == int(not early), "credit only")
    append(r, THREAD, 14)
    Replay.call(r, PICK, (), THREAD)
    r.store(CURRENT, THREAD)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], CTX)
    prefix = [(TRACE, (0x3f, 5), 0)]
    suffix = [RELEASE, RELEASE, INFO, *([] if early else MATCH), (FREE, (JOB,), 0)]
    if when == "credit":
        until(r, FINISHED, STOP, *prefix, *suffix)
    else:
        until(r, FINISHED, SWITCH, *prefix)
        v.require(r.load(CURRENT) == bulk.IDLE and r.load(SEM) == THREAD
                  and r.load(SEM+8) == 0xffffffff and not r.load(bulk.HEAD)
                  and r.load(CTX+28) == JOB, "waiting without timer")
        if when == "missing":
            return
        saved, lr = r.cpu.context_save(), r.cpu.reg_read(UC_ARM_REG_LR)
        r.store(CURRENT+4, 1)
        notify(r)
        r.store(CURRENT+4, 0)
        until(r, 0x80000a97, SWITCH)
        v.require(r.load(CURRENT) == THREAD, "completion woke IPC")
        r.cpu.context_restore(saved)
        until(r, lr, STOP, *suffix)
    v.require(not r.load(SEM+8) and not r.load(CTX+28) and r.load(CTX+40) == CTX+40
              and r.load(FLAG) == 1, "job retired after callback")


def trial(r, when="credit", early=False, status=1):
    inbox = start(r, status)
    saved = r.cpu.context_save()
    calls, _ = install(r)
    visits = []
    def observe(cpu, pc, size, data):
        visits.append((cpu.reg_read(UC_ARM_REG_LR), r.load(SEQ+32)))
    r.cpu.hook_add(UC_HOOK_CODE, observe, begin=CALL-1, end=CALL-1)
    submit(r, when != "declined")
    if early:
        finish(r, when, True)
        i = next(i for i, c in enumerate(calls) if c[0] == 0x10ea)+1
        calls[i:i] = MATCH
    r.cpu.context_restore(saved)
    until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 1), 0), *calls)
    if not early and when != "declined":
        finish(r, when, False)
    ok = when in ("credit", "waiting")
    v.require(visits == ([(0x80008129, 0 if early else 0x102080)] if ok else [])
              and r.load(SEQ+32) == (0x2080 if ok else 0x102080) and r.load(inbox+16) == 10,
              "file rendezvous")
    return r.load(SEQ+32)


def exercise(r):
    transport(r, 1, True, "prop")


def sweep(rom):
    for status in (1, 2):
        for when in ("credit", "waiting", "missing", "declined"):
            for early in ((False, True) if when in ("credit", "waiting") else (False,)):
                mask = trial(Replay(rom), when, early, status)
                print("PASS: peer", status, when, early, hex(mask))


if __name__ == "__main__":
    run("v910", exercise, [], "64 file setups with an earlier completion control")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
