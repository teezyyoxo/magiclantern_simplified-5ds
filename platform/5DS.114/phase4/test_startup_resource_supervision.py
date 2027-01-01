# SPDX-License-Identifier: GPL-2.0-or-later
"""V741–750. Resolve resource and power wake-ups in one startup scheduler."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE

from test_services import REGS, Replay
from test_startup_ipc_idle_recovery import IdleReplay
from test_startup_ipc_paired_delivery import complete, park, pending
from test_startup_reboot_clock import (ACK, AFTER, ALARM, ASSERT, CLOCK, DECISION, DISPATCH,
                                       DUE, LINE_ID, MASK, OWNER, POWER_TASK, PROP, STAGES,
                                       TICK, check_usb, clock_setup, expire, semaphore, stalled,
                                       suspend_task, timestamp, vector)
from test_startup_resource_power_clock import (ACTION, ACTIVE, COUNT, CURRENT, DEFER, EVENT,
                                               GATE, MSG, OBJECT, PICK, PRIORITY, RESOURCE,
                                               STAGE, START, SWITCH, TASK, UC_ARM_REG_SP,
                                               WORK_TOP, append, bulk, configure, consume,
                                               dispatch, park_worker, pulse, queue, start,
                                               trial as worker_trial, until)
from test_startup_resource_interval import POOL
from test_startup_worker import CLOCK as ELAPSED
from test_startup_usb_abort_review import (IGNORED, LABEL, MASK as POWER_MASK, NODE, TICK as STEP,
                                           call)
from test_startup_usb_ipc_recovery import overlap, release_usb, resume, service
from test_startup_reboot_timing import monitor
from test_startup_services import COMPLETE, LOG, POST
from test_usb_replay import bundle, run, v, verify_v33

# Times are supplied worker dispatches on the V700 clock. Both tasks use priority 17.
ORIGINS = {"quiet": 15420, "release": 15420, "last": 44890, "success": 44890,
           "tie": 44900, "interrupt": 44900, "stage": 44900, "partial": 44900,
           "after": 44910}
SEQ, DATA, INBOX = 0x325200, 0x325300, 0x20018


def stage_control(r, partial):
    # Exercise a separate resource completion at the callback boundary. It
    # is not inferred from the worker's early-exit calculation in this run.
    saved = r.cpu.context_save()
    old = r.load(0x4520)
    q = r.load(0x5d50)+11*44
    queue(r, q, 10, DATA)
    r.store(0x46bc, 12)
    r.store(0x4520, SEQ)
    for offset, value in ((0, r.load(0xfe744388)), (12, INBOX), (24, 6), (28, 1),
                          (32, 0x208 if partial else 0x200)):
        r.store(SEQ+offset, value)
    r.code.extend([(COMPLETE-1, 0xfe0f15c6), (0xfe0fcff6, 0xfe0fd098), (POST, POST+4)])
    Replay.call(r, COMPLETE, (0x200,), 0, (LOG, (0, 2), 0), (LOG, (0, 3), 0))
    v.require(r.load(SEQ+32) == (8 if partial else 0) and r.load(q+16) >> 16 == int(not partial)
              and r.load(DATA) == int(not partial) and r.load(CURRENT) == RESOURCE,
              "independent stage queue")
    r.store(0x4520, old)
    r.cpu.context_restore(saved)


def timeout(r, power, credit):
    until(r, power[0]+1, AFTER)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(bulk.HEAD), "original timeout")
    expire(r)
    r.code.append((ASSERT, ASSERT+4))
    until(r, ASSERT, DECISION)
    suspend_task(r, DECISION+1)
    stalled(r, credit)


def together(r, stage, profile):
    seen, _, power = pending(r, stage)
    clock_setup(r)
    origin = ORIGINS[profile]
    due = origin+110
    repeat = profile != "quiet"
    success = profile == "success"
    credit = int(profile == "interrupt")
    # Start on the first 10 ms boundary after the 15,412 ms check. The alarm
    # comparison at 45,010 ms retains the original 45,005 ms V600 deadline.
    r.store(CLOCK, 15)
    r.store(CLOCK+4, 420000000)
    callbacks = []
    watch = r.cpu.hook_add(UC_HOOK_CODE, lambda *_: callbacks.append(timestamp(r, CLOCK)),
                           begin=TICK-1, end=TICK-1)
    allowed = frozenset()
    for ms in range(15420, 45241, 10):
        wake = repeat and ms == due
        expiry = not success and ms == 45010
        if ms > 15420:
            frame = worker if wake else power if expiry else None
            # Interrupt-only routines include the logger. Keep them out of task calls.
            r.allowed = allowed
            try:
                pulse(r, ms, frame, RESOURCE if wake else POWER_TASK, post=wake)
            finally:
                r.allowed = frozenset()
        if ms == origin:
            q, worker, visits = start(r, int(repeat))
            v.require(r.load(RESOURCE+8) == r.load(POWER_TASK+8) == PRIORITY,
                      "same priority")
        if isinstance(r, IdleReplay) and ms in (15420, origin):
            allowed = frozenset(pc for lo, hi in (*r.code, *DISPATCH, *MASK)
                                  for pc in range(lo, hi, 2))
        if wake and expiry:
            v.require(r.load(CURRENT) == RESOURCE and r.load(RESOURCE+4) == POWER_TASK
                      and r.load(POWER_TASK) == RESOURCE and not r.load(semaphore(r, ACK))
                      and not r.load(bulk.HEAD), "resource first with timeout already selected")
            if credit:
                saved = r.cpu.context_save()
                vector(r)
                r.cpu.context_restore(saved)
                v.require(r.load(semaphore(r, ACK)+8) == 1, "signal before caller continued")
            if profile in ("stage", "partial"):
                stage_control(r, profile == "partial")
            until(r, worker[0]+1, SWITCH, *consume(MSG))
            v.require(r.load(CURRENT) == POWER_TASK and r.load(q) == RESOURCE, "power next")
            until(r, SWITCH+1, power[0])
        elif wake:
            dispatch(r, q, worker, visits)
        if expiry:
            timeout(r, power, credit)
        if success and wake:
            vector(r, power)
            until(r, power[0]+1, bulk.REARM)
            v.require(tuple(r.cpu.reg_read(k) for k in REGS[:2]) == (0, 0), "cancel deadline")
            until(r, 0xfe0f7955, AFTER)
            v.require(not r.cpu.reg_read(REGS[0]), "completion before timer")
            complete(r)
        if ms in (45000, 45010, 45240):
            v.require(timestamp(r, ALARM) == bulk.stamp(DUE if ms < 45010 and not success else 0),
                      "clock alarm")
    # Later scheduler probes call TICK directly, outside the clock vector.
    r.cpu.hook_del(watch)
    for later in (120000, 300000):
        service(r, later, bulk.IDLE)
        check_usb(r)
        if not success:
            stalled(r, credit)
    expected = [("controller", PROP)]
    if credit or success:
        expected.append(("completion", LINE_ID))
    v.require(seen == expected and callbacks == ([] if success else [bulk.stamp(45010)])
              and visits == [RESOURCE]*(1+int(repeat)) and not r.load(COUNT)
              and r.load(ACTIVE) == ACTIVE and r.load(q) == RESOURCE
              and r.load(semaphore(r, OWNER)+8) == int(success), "final task state")


def spanning(r, stage, origin, repeat):
    """Keep the existing power timer and add resource work before USB release."""
    saved, visits, history = [], [], []
    seen = monitor(r)
    due = origin+110

    def deadline(replay, frames, next_dma):
        previous = replay.code[:]
        overlap(replay, frames, next_dma, saved)
        v.require(15150 <= next_dma <= 15152 and r.load(CURRENT) == bulk.IDLE
                  and r.load(bulk.HELD) and r.load(ACTIVE+4) == NODE
                  and r.load(NODE+20) == 410, "pending power timer and USB lock")
        clock_setup(r)
        # V740 initializes an empty pool. Retain the V600 allocator and its
        # existing two-node ring across that fixture setup, before any ticks.
        pool = bytes(r.cpu.mem_read(POOL, 0x94))
        q = configure(r)
        r.cpu.mem_write(POOL, pool)
        v.require(r.load(ACTIVE+4) == NODE and r.load(COUNT) == 1, "power timer retained")
        r.store(CLOCK, 15)
        r.store(CLOCK+4, 0)
        r.cpu.hook_add(UC_HOOK_CODE, lambda *_: visits.append(r.load(CURRENT)),
                       begin=ACTION, end=ACTION)
        for ms in range(15010, 15151, 10):
            wake = repeat and ms == due
            pulse(r, ms, worker if wake else None, post=wake)
            if wake:
                worker = dispatch_shared(r, q, worker, visits)
            if ms == origin:
                calls = []
                for i in range(1+repeat):
                    msg = MSG+16*i
                    Replay.call(r, STAGE, (TASK, OBJECT, EVENT, 0, 0), 0, (0x10ea, (16,), msg))
                    calls.extend(consume(msg))
                append(r, RESOURCE, PRIORITY)
                Replay.call(r, PICK, (), RESOURCE)
                r.store(CURRENT, RESOURCE)
                r.cpu.reg_write(UC_ARM_REG_SP, WORK_TOP)
                r.cpu.reg_write(REGS[0], TASK)
                r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
                until(r, START, SWITCH, *calls)
                worker = park_worker(r, q)
                v.require(r.load(COUNT) == 2 and r.load(ACTIVE+4) == NODE+64
                          and r.load(NODE+84) == due-15000, "two ordered timer nodes")
        history.extend((q, worker))
        saved[3] = replay.code[:]
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    q, worker = history
    at_release = []

    def watch(cpu, access, address, size, value, data):
        if not value:
            at_release.append((r.load(COUNT), r.load(DEFER), len(visits)))

    hook = r.cpu.hook_add(UC_HOOK_MEM_WRITE, watch, begin=bulk.HELD, end=bulk.HELD)
    try:
        release_usb(r, frames, now)
    finally:
        r.cpu.hook_del(hook)
    early = due <= 15150
    expected = (1+int(not early or repeat), int(not early and repeat), 1+int(early and repeat))
    v.require(outer == DUE and at_release == [expected] and 15180 < now+20 < 15190,
              f"timer state at USB release {at_release}")
    _, power, _, r.code, _ = saved
    r.store(0x46bc, 11)
    # The USB fixture services its own scheduler from 15,150 to 15,180.
    # Replay those three periodic ticks together. No selected deadline
    # falls inside this interval.
    v.require(r.load(r.load(ACTIVE+4)+20) > 180, "no skipped expiry")
    for ms in range(15160, 15401, 10):
        wake = repeat and ms == due
        pulse(r, ms, worker if wake else None, post=wake)
        if wake:
            worker = dispatch_shared(r, q, worker, visits)
    v.require(r.load(COUNT) == 1 and r.load(ACTIVE+4) == NODE and r.load(ELAPSED) == 400
              and visits == [RESOURCE]*(1+repeat) and r.load(q) == RESOURCE, "power alarm remains")
    r.store(CURRENT+4, 1)
    call(r, STEP, (10000000,), LABEL, IGNORED, (0xfe3f3e0c, (140, 22, None, 0x8000), 0))
    r.store(CURRENT+4, 0)
    v.require(r.load(POWER_MASK) == 0x8000 and not r.load(COUNT)
              and r.load(ACTIVE) == ACTIVE, "both timers consumed")
    service(r, 15412, bulk.IDLE, DUE)
    service(r, DUE, POWER_TASK)
    resume(r, power, False)
    park(r)
    service(r, 300000, bulk.IDLE)
    stalled(r, 0)
    check_usb(r)
    v.require(seen == [("controller", PROP)], "no independent reboot or processor signal")
    return expected


def dispatch_shared(r, q, worker, visits):
    until(r, worker[0]+1, SWITCH, *consume(MSG))
    parked = park_worker(r, q)
    v.require(visits == [RESOURCE, RESOURCE] and not r.load(DEFER) and not r.load(GATE)
              and r.load(COUNT) == 2, "resource rearmed alongside the power timer")
    return parked


def exercise(r):
    worker_trial(r, 2, True, 44900)


def sweep(rom):
    for stage in STAGES:
        for origin in (15010, 15030, 15080, 15140):
            for repeat in (0, 1):
                state = spanning(IdleReplay(rom), stage, origin, repeat)
                print("PASS: release", stage, origin, repeat, *state)
        for profile in ORIGINS:
            together(IdleReplay(rom), stage, profile)
            print("PASS: combined", stage, profile, "power", 0 if profile == "success" else 9,
                  "USB suspended")


if __name__ == "__main__":
    run("v750", exercise, [], "64 timer returns with two repeats and a closed resource gate")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
