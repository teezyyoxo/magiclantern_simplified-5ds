# SPDX-License-Identifier: GPL-2.0-or-later
"""V311–320. Compare the private controller timer to the enclosing USB wait."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_usb_client_start import REPORT
from test_startup_usb_flag_timing import ISR, LOG
from test_startup_usb_handoff_decode import DECODED
from test_startup_usb_handoff_enable import COMPLETE, INSTALL
from test_startup_usb_handoff_work import (CONTROL as PIN, ENTER, LEAVE, MASK, SCAN, START)
from test_startup_usb_natural_stop import RECORD, finish
from test_startup_usb_natural_wake import wake
from test_startup_fpga import INNER
from test_startup_usb_access_budget import (ACCESS, BLOCK, BUS, CREATE, DELETE, GET, POST,
                                            READ, REPLY, SET, SPACE, WAKE, WRITE, issue)
from test_startup_usb_controller_start import (CLIENT, CURRENT, DISPATCH, DONE, FREE, HEAD,
                                              IDLE, MANAGER, OUT, PROGRAM, SWITCH, UC_ARM_REG_LR,
                                              WORKER, begin, enable, idle_call, opened, origin,
                                              service, sleep, stamp, until)
from test_startup_usb_gate_ready import REARM
from test_startup_usb_setup_budget import CONTROL
from test_usb_replay import bundle, run, v, verify_v33

PRIVATE = DONE+24
TOKEN = 74


def prepare(r):
    r.store(0x46b4, 37)
    for offset, value in ((24, 51), (28, 52), (32, 53), (48, 0)):
        r.store(BUS+offset, value)
    r.code.extend([(ACCESS, 0xfe4de334), (0xfe3de1d8, 0xfe3de2a8), (REPLY, REPLY+8)])
    services = {CREATE, DELETE, GET, POST, SPACE, SET, WAKE}
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in services)]


def block(r, pc, calls, transaction, now, outer):
    r.cpu.mem_write(PRIVATE, bytes(24))
    r.store(PRIVATE+12, 1)
    until(r, pc, INNER, *calls, *issue(r, TOKEN, *transaction))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:2]) == (TOKEN, 5000)
              and r.load(HEAD) == outer+40 and r.load(DONE) == outer, "independent take")
    due = now+5000
    outer_due = (r.load(outer+52), r.load(outer+56))
    inner_first = stamp(due) < outer_due
    arm = [(PROGRAM, stamp(due), 0)] if inner_first else []
    until(r, INNER+1, SWITCH, origin(r, now), *arm)
    first, last = (WORKER, outer) if inner_first else (outer, WORKER)
    v.require(r.load(CURRENT) == IDLE and r.load(PRIVATE) == WORKER
              and r.load(HEAD) == first+40 and r.load(HEAD+4) == last+40
              and r.load(DONE) == outer, "nested timeout")
    return r.cpu.context_save()


def reply(r, frame, now, due, deadline, value=0):
    r.store(CURRENT+4, 1)
    idle_call(r, REPLY+1, value, r.load(BLOCK+12))
    v.require(not r.load(PRIVATE) and not r.load(PRIVATE+8)
              and r.load(CURRENT) == IDLE and r.load(DONE), "deferred callback")
    r.store(CURRENT+4, 0)
    service(r, now, WORKER, min(due, deadline))
    r.cpu.context_restore(frame)
    arm = [(REARM, stamp(deadline), 0)] if due < deadline else []
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), INNER+4, *arm)
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(PRIVATE+8)
              and r.load(HEAD) == r.load(DONE)+40, "inner return")


def controls(r):
    begin(r)
    pc = sleep(r, DISPATCH, 0, [(FREE, (OUT,), 0)])
    prepare(r)
    frame = block(r, pc, [], (CONTROL, 4, 1), 20, MANAGER)
    reply(r, frame, 5019, 5020, 15000)
    frame = block(r, INNER+5, [(DELETE, (TOKEN,), 0)], (CONTROL, 4, 17), 5019, MANAGER)
    reply(r, frame, 10018, 10019, 15000)
    until(r, INNER+5, 0xfe49ce00, (DELETE, (TOKEN,), 0))
    v.require(r.load(DONE) == MANAGER and r.load(CURRENT) == WORKER, "two control writes")


LOGGED = (LOG, (49, 1), 0)


def scanning(r):
    client = enable(r, opened(r, "receive"), 40)
    for page in (MASK & ~4095, PIN & ~4095):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.code.extend([(START, 0xfe49ddf0), (SCAN, 0xfe49de54)])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (LOG, ENTER, LEAVE))]
    prepare(r)
    return client


def operations():
    pre = [(FREE, (OUT,), 0), (0xfe52a4cc, (49,), 0), (ENTER, (), 7), (LEAVE, (7,), 0)]
    yield pre, (WRITE, 0x8a, 8)
    yield [], (WRITE, 0x88, 0x2001)
    for i in range(31):
        calls = [(ENTER, (), 5), (LEAVE, (5,), 0)] if not i else [LOGGED]
        yield calls, (READ, 0x80+i+int(i >= 13), 0)
    yield [LOGGED], (READ, 0x99, 0)


def scan(r, delay):
    client = scanning(r)
    pc, now = DECODED+1, 40
    delete = (DELETE, (TOKEN,), 0)
    for i, (steps, op) in enumerate(operations()):
        frame = block(r, pc, [*([delete] if i else []), *steps], op, now, CLIENT)
        if now+delay >= 10040:
            service(r, 10040, CLIENT, now+5000)
            r.cpu.context_restore(client)
            until(r, r.cpu.reg_read(UC_ARM_REG_LR), REPORT)
            v.require(r.cpu.reg_read(REGS[2]) == 0x166 and not r.load(RECORD+36)
                      and r.load(PRIVATE) == WORKER and not r.load(DONE)
                      and r.load(HEAD) == WORKER+40, "client first")
            return i
        reply(r, frame, now+delay, now+5000, 10040)
        now += delay
        pc = INNER+5
    until(r, pc, COMPLETE, delete, LOGGED, (INSTALL, (None, 170, ISR+1, 0), 0))
    wake(r)
    finish(r, client)
    return 34


def private_expiry(r, setup):
    if setup:
        begin(r)
        pc = sleep(r, DISPATCH, 0, [(FREE, (OUT,), 0)])
        prepare(r)
        frame = block(r, pc, [], (CONTROL, 4, 1), 20, MANAGER)
        outer, expiry, deadline = MANAGER, 5020, 15000
    else:
        scanning(r)
        pre, op = next(operations())
        frame = block(r, DECODED+1, pre, op, 40, CLIENT)
        outer, expiry, deadline = CLIENT, 5040, 10040
    service(r, expiry-1, IDLE, expiry)
    service(r, expiry, WORKER, deadline)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), INNER+4)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(PRIVATE)
              and r.load(HEAD) == outer+40 and r.load(DONE) == outer, "private timeout")
    until(r, INNER+5, REPORT)
    v.require(r.cpu.reg_read(REGS[2]) == 0x451, "controller diagnostic")
    return frame


def exercise(r):
    controls(r)
    private_expiry(r, True)
    private_expiry(r, False)


def sweep(rom):
    for delay in (0, 1, 10, 150, 250, 294, 295, 300, 500, 999, 1000, 1001,
                  2100, 2499, 2500, 2501, 3333, 3334, 4900, 4999):
        count = scan(Replay(rom), delay)
        expected = min(34, 9999//delay) if delay else 34
        v.require(count == expected, "count before outer deadline")
        print("PASS: service ms", delay, "completed", count,
              "enabled" if count == 34 else "client diagnostic with worker pending")


if __name__ == "__main__":
    run("v320", exercise, [], "128 control callbacks and 128 private timeouts with outer waits live")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
