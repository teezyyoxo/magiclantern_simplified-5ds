# SPDX-License-Identifier: GPL-2.0-or-later
"""V791–800. Race actual resource publication against the independent power waiter."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP
from test_services import REGS, STACK, STOP, Replay
from test_startup_ipc_paired_delivery import complete, pending
from test_startup_reboot_clock import (ACK, AFTER, ALARM, CLOCK, DUE, LINE_ID, OWNER, POWER_TASK,
                                       PROP, STAGES, check_usb, clock_setup, semaphore, service,
                                       stalled, timestamp, vector)
from test_startup_resource_supervision import timeout
from test_startup_resource_usb_delivery import (COUNT, CURRENT, GATE, MSG, RESOURCE, SEQ, SWITCH,
                                                begin, bulk, check, consume, dispatch, pulse,
                                                trial as restored, until)
from test_startup_resume_control import CONTROL, RESUME
from test_usb_replay import bundle, run, v, verify_v33

ORIGIN = {"before": 44890, "ack": 44890, "tie": 44900, "partial": 44900,
          "unready": 44900, "error": 44900, "error_ack": 44890,
          "late_ack": 44900, "after": 44910, "late": 45000}


def trial(r, stage, order):
    seen, _, power = pending(r, stage)
    clock_setup(r)
    origin = ORIGIN[order]
    due = origin+110
    partial = order == "partial"
    ready = order != "unready"
    status = 2 if order in ("error", "error_ack") else int(ready)
    early, late = order in ("ack", "error_ack"), order == "late_ack"
    # Place the first dispatch at a supplied 10 ms boundary. Keep the
    # existing power alarm and execute every following interrupt.
    r.store(CLOCK, bulk.stamp(origin)[0])
    r.store(CLOCK+4, bulk.stamp(origin)[1])
    selections = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: selections.append(r.load(CURRENT)),
                   begin=RESUME, end=RESUME)
    # Return the property services used during power setup to the checked
    # boundaries of the storage fixture before dispatching event 17.
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (0xfe466168, 0xfe4661f4))]
    callbacks = []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: callbacks.append(timestamp(r, CLOCK)),
                   begin=0xfe1428cc, end=0xfe1428cc)
    state = begin(r, partial, 48, status)
    q, worker, visits, target = state[:4]
    for ms in range(origin+10, due+111, 10):
        wake = ms == due
        expiry = ms == 45010 and not early
        frame = worker if wake else power if expiry else None
        pulse(r, ms, frame, RESOURCE if wake else POWER_TASK, post=wake)
        if wake and expiry:
            v.require(r.load(RESOURCE+4) == POWER_TASK and r.load(POWER_TASK) == RESOURCE
                      and not r.load(semaphore(r, ACK)) and not r.load(bulk.HEAD),
                      "power timeout already selected")
            if late:
                saved = r.cpu.context_save()
                vector(r)
                r.cpu.context_restore(saved)
                v.require(r.load(semaphore(r, ACK)+8) == 1, "late credit")
            calls = consume(MSG)
            calls[2:2] = state[-1]
            until(r, worker[0]+1, SWITCH, *calls)
            check(r, state, partial)
            v.require(r.load(CURRENT) == POWER_TASK, "resource yielded to power")
            until(r, SWITCH+1, power[0])
        elif wake:
            dispatch(r, q, worker, visits, *state[-1])
            check(r, state, partial)
        if expiry:
            timeout(r, power, int(late))
        if early and wake:
            vector(r, power)
            until(r, power[0]+1, bulk.REARM)
            v.require(tuple(r.cpu.reg_read(k) for k in REGS[:2]) == (0, 0), "cancel alarm")
            until(r, 0xfe0f7955, AFTER)
            v.require(not r.cpu.reg_read(REGS[0]), "power completion")
            complete(r)
        armed = ms < 45010 and not (early and ms >= due)
        v.require(timestamp(r, ALARM) == bulk.stamp(DUE if armed else 0)
                  and r.load(CURRENT) == bulk.IDLE and bulk.suspended(r, bulk.MANAGER)
                  and r.load(bulk.DONE+8) == 1 and not r.load(bulk.HELD)
                  and r.load(target+16) >> 16 == int(ms >= due and ready and not partial),
                  "stage result, power alarm and USB owner")
    v.require(callbacks == ([bulk.stamp(due)] if ready else []), "resource callback time")
    for later in (120000, 180000, 300000):
        service(r, later, bulk.IDLE)
        check_usb(r)
        check(r, state, partial)
        if not early:
            stalled(r, int(late))
    expected = [("controller", PROP)]
    if early or late:
        expected.append(("completion", LINE_ID))
    v.require(not selections and seen == expected and r.load(GATE) and not r.load(COUNT)
              and r.load(semaphore(r, OWNER)+8) == int(early), "no independent resume")
    # Positive control. Use the same manager and the same outstanding token.
    r.code.extend(CONTROL)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 2)
    until(r, RESUME, SWITCH)
    v.require(selections == [bulk.IDLE] and r.load(CURRENT) == bulk.MANAGER
              and not bulk.suspended(r, bulk.MANAGER) and r.load(bulk.DONE+8) == 1
              and r.load(SEQ+32) == (0x200 if not ready else 8 if partial else 0),
              "explicit selection preserves resource result")


def exercise(r):
    restored(r, True, 48)


def sweep(rom):
    for stage in STAGES:
        for order, origin in ORIGIN.items():
            trial(Replay(rom), stage, order)
            print("PASS: joint", stage, order, origin+110, "power",
                  0 if order in ("ack", "error_ack") else 9,
                  "stage", int(order not in ("partial", "unready")), "USB explicit only")


if __name__ == "__main__":
    run("v800", exercise, [], "64 restored workers with 0x008 still pending after resource completion")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
