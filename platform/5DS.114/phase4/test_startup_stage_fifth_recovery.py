# SPDX-License-Identifier: GPL-2.0-or-later
"""V991–1000. Keep USB suspended through the peer wait, index five and task return."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STOP, Replay
from test_startup_stage_client_setup import deliver, enter_client, park_client
from test_startup_stage_fifth_consumer import declare, terminal
from test_startup_stage_fourth_consumer import (CONSUMER, drain, fourth, initial, preserve_file,
                                                stage_three, stage_two)
from test_startup_stage_fourth_queue import setup
from test_startup_stage_fourth_recovery import USB, page
from test_startup_stage_peer_clock import (AGAIN, CALL, CTX, CURRENT, FINISHED, FLAG, FREE, INFO,
                                           JOB, MATCH, PICK, RELEASE, SEM, SEQ, SWITCH, THREAD,
                                           TRACE, append, bulk, notify, queue, seed, submit, transport,
                                           until)
from test_startup_stage_service_recovery import (AFTER, BUILDER, CLOCK, LINE_ID, MSG, POWER_TASK,
                                                 PROP, RESOURCE, RESUME, STAGES, begin, check_usb,
                                                 clock_setup, complete, consume, control, order, pulse,
                                                 stalled, timeout, vector, waiting)
from test_startup_usb_priority_ties import row
from test_usb_replay import bundle, run, v, verify_v33

BOX, GET = 0x20006, 0xfe3f4498
STACK_TOP = 0x343000


def wait(r):
    # Keep all existing USB and power semaphore objects in place. Reserve
    # one further entry for this request before scheduling its completion.
    base, count = r.load(0x5d38), r.load(0x46b4)
    page(r, STACK_TOP-4)
    submit(r)
    r.store(0x5d38, base)
    r.store(0x46b4, count+1)
    r.store(CTX+20, (count+1)*2)
    sem = base+24*count
    v.require(r.cpu.mem_read(sem, 24) == bytes(24), "unused semaphore")
    r.cpu.mem_write(sem, bytes(r.cpu.mem_read(SEM, 24)))
    append(r, THREAD, 14)
    Replay.call(r, PICK, (), THREAD)
    r.store(CURRENT, THREAD)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], CTX)
    until(r, FINISHED, SWITCH, (TRACE, (0x3f, 5), 0))
    lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(THREAD+80) == sp-64 and r.load(sp-12) == lr
              and r.load(CURRENT) == bulk.IDLE, "saved peer frame")
    blocked(r, sem)
    return lr, sp, sem


def blocked(r, sem):
    v.require(r.load(CTX+28) == JOB and r.load(sem) == THREAD
              and r.load(sem+8) == 0xffffffff, "original sender still waiting")


def wake(r, frame):
    lr, sp, sem = frame
    blocked(r, sem)
    r.store(CURRENT+4, 1)
    notify(r)
    r.store(CURRENT+4, 0)
    until(r, 0x80000a97, SWITCH)
    v.require(r.load(CURRENT) == THREAD, "peer selected")
    until(r, SWITCH+1, lr-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "peer stack restored")
    until(r, lr, STOP, RELEASE, RELEASE, INFO, *MATCH, (FREE, (JOB,), 0))
    v.require(not r.load(CTX+28) and r.load(CTX+40) == CTX+40 and not r.load(sem+8)
              and r.load(FLAG) == 1, "completion retired original record")
    # The next IPC receive is an explicit scheduling boundary. Use an empty
    # replay queue so the sender cannot stay runnable across later ticks.
    q = r.load(0x5d50)+2*44
    v.require(not r.load(q+16), "unused replay queue")
    queue(r, q, 4, THREAD+128)
    r.code.append((GET, GET+4))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK_TOP)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (BOX, THREAD+160, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, GET, SWITCH)
    v.require(r.load(q) == THREAD and r.load(CURRENT) == bulk.IDLE, "peer parked")
    until(r, SWITCH+1, 0xfe27d9e4)


def overlap(r, stage, profile):
    seen, power, _ = waiting(r, stage)
    clock_setup(r)
    success = profile == "ack"
    origin = 44890 if success else 44900
    r.store(CLOCK, bulk.stamp(origin)[0])
    r.store(CLOCK+4, bulk.stamp(origin)[1])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in
              (0xfe466168, 0xfe4661f4, 0xfe465ce2, 0xfe3f4428, 0xfe3f4278))]
    state = begin(r, False, 48, 2 if profile == "error" else 1)
    q, worker, actions, inbox = state[:4]
    context = seed(r, inbox, True)
    frame = wait(r)
    for ms in range(origin+10, origin+120, 10):
        wake = ms == origin+110
        pulse(r, ms, worker if wake else None, RESOURCE, post=wake)
    steps = consume(MSG)
    steps[2:2] = state[-1]
    until(r, worker[0]+1, SWITCH, *steps)
    v.require(r.load(q) == RESOURCE and actions == [RESOURCE]*2 and state[4] == state[5]
              and r.load(inbox+16) >> 16 == 1, "resource released index one")
    if success:
        vector(r, power)
        until(r, power[0]+1, bulk.REARM)
        until(r, 0xfe0f7955, AFTER)
        v.require(not r.cpu.reg_read(REGS[0]), "power acknowledged before expiry")
        complete(r)
    else:
        v.require(r.load(CURRENT) == POWER_TASK, "power runs at expiry")
        until(r, SWITCH+1, power[0])
        timeout(r, power, bulk.IDLE, 0)
    check_usb(r)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(USB+12) == 1
              and r.load(USB+24) == 0x20002, "live driver")
    r.cpu.context_restore(context)
    until(r, 0xfe0fceef, AGAIN-1)
    blocked(r, frame[2])
    return inbox, seen, frame, origin




def supplied_exit(r, profile):
    terminal(r, int(profile == "late"), int(profile == "error"))
    check_usb(r)
    # The OS return trampoline is supplied. Remove only the finished
    # task from its single-entry ready row, then run the scheduler.
    order(r, CONSUMER)
    r.cpu.mem_write(row(), bytes(8))
    until(r, 0x80000a97, SWITCH)
    v.require(r.load(CURRENT) == bulk.IDLE, "idle after supplied retirement")


def trial(r, stage="header", profile="tie", finish=supplied_exit, caller=STOP+1, driver=None, *, driver_posts=1):
    inbox, signals, peer, origin = overlap(r, stage, profile)
    events = []
    for p in (BUILDER, RESUME, CALL-1, 0xfe5e16b0, 0xfe5e16e0, 0xfe0f12d0, 0xfe0fcf2a):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: events.append(pc), begin=p, end=p)
    position = int(profile in ("ack", "late"))
    frame, deliveries = initial(r, position)
    saved = r.cpu.context_save()
    v.require(r.load(FLAG) == 1, "file participant")
    if profile == "tie":
        wake(r, peer)
    drain(r, deliveries, position)
    listener = preserve_file(r)
    delay = 220 if profile in ("late", "missing") else 0
    for elapsed in range(120, 111+delay, 10):
        pulse(r, origin+elapsed)
        blocked(r, peer[2])
    missing = profile == "missing"
    if not missing and profile != "tie":
        wake(r, peer)
    r.cpu.context_restore(saved)
    v.require(r.load(SEQ+32) == (0x100000 if missing else 0)
              and r.load(inbox+16) >> 16 == int(not missing), "peer participation")
    expected = []
    if not missing:
        expected = [CALL-1, 0xfe5e16b0, 0xfe5e16e0]
        r.code = [(a, b) for a, b in r.code if not a <= 0xfe3f4278 < b]
        v.require(stage_two(r, inbox, "last") == 0, "client signals")
        stage_three(r, inbox, listener, True)
        declare(r)
        value = 255 if profile == "held" else 0
        fourth(r, frame, False, value, False, setup)
        before = enter_client(r, inbox, 0x209000 if value else 0x9000, True, caller)
        mask = deliver(r, before)
        park_client(r, inbox, mask)
        if profile != "held":
            v.require(not mask, "ready for last stage")
            finish(r, profile)
            expected.extend([0xfe0f12d0, 0xfe0fcf2a])
            for elapsed in range(120+delay, 221+delay, 10):
                pulse(r, origin+elapsed)
                check_usb(r)
        else:
            v.require(mask == 0x200000, "property still waiting")
    expected_signals = [("controller", PROP)]
    if profile == "ack":
        expected_signals.append(("completion", LINE_ID))
    check_usb(r)
    if profile != "ack":
        stalled(r, 0)
    v.require(events == expected and signals == expected_signals
              and r.load(USB+24) == 0x20002 and r.load(bulk.QUEUE) == bulk.WORKER,
              "no independent request or resume")
    if driver is not None:
        driver(r)
        expected.extend([BUILDER]*driver_posts)
    control(r, False)
    v.require(events == expected+[RESUME], "explicit recovery control")
    return "peer" if missing else "property" if profile == "held" else "returned"


def exercise(r):
    transport(r, 1, False, "file")


def sweep(rom):
    for stage in STAGES:
        for profile in ("tie", "late", "missing", "error", "ack", "held"):
            outcome = trial(Replay(rom), stage, profile)
            print("PASS: recovery", stage, profile, outcome, "explicit only")


if __name__ == "__main__":
    run("v1000", exercise, [], "64 service queue comparisons with the first resource result")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
