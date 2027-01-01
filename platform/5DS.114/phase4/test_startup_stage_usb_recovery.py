# SPDX-License-Identifier: GPL-2.0-or-later
"""V841–850. Schedule the stage consumer alongside the USB and power tasks."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP, Replay
from test_startup_ipc_paired_delivery import (BELL, PACKED, TX, VECTOR, complete, interrupt,
                                               monitor, overlap, release_usb, save_waiter)
from test_startup_reboot_clock import (ACK, AFTER, ALARM, ASSERT, CLOCK, DECISION, DUE, LINE_ID,
                                       OWNER, POWER_TASK, PROP, STAGES, check_usb, clock_setup,
                                       expire, semaphore, service, stalled, timestamp, vector)
from test_startup_later import SERVICES
from test_startup_services import COMPLETE, FM
from test_startup_stage_consumer import AGAIN, advance, dispatch, page, seed, setup, signal
from test_startup_stage_handoff import ENVELOPES, words, trial as handoff
from test_startup_usb_client_switch import HEAP, POOL
from test_startup_resume_control import CONTROL as RESUME_CODE, RESUME
from test_startup_stage_handoff import (BUILDER, CONSUMER, CURRENT, FILE, FILE_BOX, LOG, MASK,
                                         MSG, PM_BOX, RESOURCE, SEQ, SWITCH, begin, block, bulk,
                                         consume, file_services, park, pulse, until)
from test_startup_stage_usb_command import SUBMIT
from test_startup_stage_usb_queue import CONTROL, DRIVER, FREE, GIVE, NEXT, POST, SEND, SLEEP
from test_usb_replay import bundle, run, v, verify_v33


def waiting(r, stage):
    # Retain the driver context at the end of the V680 release path.
    saved, seen = [], monitor(r)

    def deadline(replay, frames, due):
        previous = replay.code[:]
        overlap(replay, frames, due, saved)
        replay.code = previous
        return DUE

    frames, now, outer = bulk.recover(r, stage, [None]*14+[17], on_timeout=deadline)
    release_usb(r, frames, now)
    v.require(r.cpu.reg_read(REGS[2]) == bulk.WORKER+80, "USB worker switch")
    parked = r.cpu.context_save(), r.code[:]
    entry, power, _, r.code, count = saved
    v.require(outer == DUE and entry == VECTOR+8*LINE_ID and count == 8, "power waiter")
    r.store(0x46bc, count)
    interrupt(r, 0x8000)
    service(r, 15412, bulk.IDLE, DUE)
    waiter = save_waiter(r, power)
    v.require(r.load(TX) == PACKED and r.load(BELL) == 0x100, "outbound notification")
    return seen, waiter, parked


def late_driver(r, parked):
    saved, r.code = parked
    v.require(r.load(DRIVER+24) == 0x20002 and r.load(bulk.QUEUE) == bulk.WORKER,
              "same blocked driver and queue")
    r.store(0xd20b0028, 0)  # Supply the idle input used in the FIFO controls.
    r.code.extend([*SUBMIT, (POST, POST+4), (GIVE, GIVE+10)])
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in
              (SLEEP, 0xfe49cdc4, 0xfe311b20, 0xfe49cc24, 0xfe311b44, 0xfe3f4508, FREE))]
    r.code.append((0xfe49cdfa, 0xfe49cebc))
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, arg in zip(REGS, (2, 0, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BUILDER+1, SWITCH, (0xfe3f4508, (12,), CONTROL))
    v.require(r.load(CURRENT) == bulk.WORKER and r.load(CONTROL) == 2
              and not r.load(bulk.QUEUE), "late command woke the worker")
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND, (FREE, (CONTROL,), 0), (0xfe49cdc4, (), 0),
          (0xfe311b20, (), 0), (0xfe49cc24, (), 0), (0xfe311b44, (), 0), (SLEEP, (20,), 0))
    until(r, SEND+1, NEXT)
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == bulk.IDLE and r.load(bulk.QUEUE) == bulk.WORKER,
              "worker parked again")
    check_usb(r)


# Times are supplied starting points. The 110 ms resource deadline, queue
# handoff and 10 ms power clock interrupts run inside the same scheduler.
CASES = {"before": (44890, 1), "tie": (44900, 1), "after": (44910, 1),
         "error": (44900, 2), "zero": (44900, 0), "ack": (44890, 1),
         "prior": (44900, 1), "flags": (44900, 1), "both": (44900, 1),
         "late_ack": (44900, 1)}


def timeout(r, power, following, credit):
    until(r, power[0]+1, AFTER)
    v.require(r.cpu.reg_read(REGS[0]) == 9 and not r.load(bulk.HEAD), "power timeout")
    expire(r)
    r.code.append((ASSERT, ASSERT+4))
    until(r, ASSERT, DECISION)
    table = r.load(0x467c)
    r.store(0x467c, POWER_TASK)
    r.store(POWER_TASK+64, 1)
    until(r, DECISION+1, SWITCH)
    r.store(0x467c, table)
    v.require(r.load(CURRENT) == following, "next task after power suspension")
    stalled(r, credit)


def consume_stage(r, inbox, frame, profile):
    v.require(r.load(CURRENT) == CONSUMER and not r.load(inbox)
              and r.load(inbox+16) == 10, "consumer next without buffering")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "restored stage stack")
    until(r, frame[0]+1, FILE, (LOG, (0, 5, None, None, 1), 0))
    v.require(r.load(SEQ+28) == 2 and r.load(SEQ+32) == MASK, "file setup entry")
    calls, messages, base = file_services(r, profile in ("prior", "both"),
                                          3 if profile in ("flags", "both") else 0)
    before = r.code
    r.code = [(a, b) for a, b in before if not any(a <= p < b for p, _, _ in calls)]
    until(r, FILE+1, 0xfe0fceee, *calls)
    r.code = before
    v.require(r.load(base+16) >> 16 == 4 and r.load(base+60) >> 16 == 2
              and len(messages) == 6 and r.load(PM_BOX+64) == messages[0][0]
              and r.load(FILE_BOX+68) == messages[5][0], "separate service traffic")
    block(r, inbox)


def trial(r, stage, profile):
    seen, power, parked = waiting(r, stage)
    clock_setup(r)
    origin, status = CASES[profile]
    due = origin+110
    success, late = profile == "ack", profile == "late_ack"
    r.store(CLOCK, bulk.stamp(origin)[0])
    r.store(CLOCK+4, bulk.stamp(origin)[1])
    visits = []

    def observe(cpu, pc, size, data):
        visits.append((pc, r.load(CURRENT), cpu.reg_read(REGS[0])))

    for point in (FILE, BUILDER, RESUME):
        r.cpu.hook_add(UC_HOOK_CODE, observe, begin=point, end=point)
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (0xfe466168, 0xfe4661f4))]
    state = begin(r, False, 48, status)
    q, worker, actions, inbox = state[:4]
    frame = park(r, inbox)
    for ms in range(origin+10, due+111, 10):
        wake = ms == due
        expiry = ms == 45010 and not success
        target = worker if wake else power if expiry else None
        pulse(r, ms, target, RESOURCE if wake else POWER_TASK, post=wake)
        stage_ready = wake and status != 0
        if wake:
            if late:
                v.require(expiry and not r.load(semaphore(r, ACK)) and not r.load(bulk.HEAD),
                          "timeout already selected")
                context = r.cpu.context_save()
                vector(r)
                r.cpu.context_restore(context)
                v.require(r.load(semaphore(r, ACK)+8) == 1, "late processor credit")
            steps = consume(MSG)
            steps[2:2] = state[-1]
            until(r, worker[0]+1, SWITCH, *steps)
            v.require(r.load(q) == RESOURCE and actions == [RESOURCE]*2 and state[4] == state[5],
                      "calculation and publication")
            if expiry:
                v.require(r.load(CURRENT) == POWER_TASK, "power wins over stage at tie")
                until(r, SWITCH+1, power[0])
            elif not stage_ready:
                v.require(r.load(CURRENT) == bulk.IDLE, "resource alone")
        if expiry:
            timeout(r, power, CONSUMER if stage_ready else bulk.IDLE, int(late))
        if stage_ready:
            consume_stage(r, inbox, frame, profile)
        if wake and success:
            vector(r, power)
            until(r, power[0]+1, bulk.REARM)
            v.require(tuple(r.cpu.reg_read(k) for k in REGS[:2]) == (0, 0), "cancel alarm")
            until(r, 0xfe0f7955, AFTER)
            v.require(not r.cpu.reg_read(REGS[0]), "successful power acknowledgement")
            complete(r)
        v.require(r.load(CURRENT) == bulk.IDLE and bulk.suspended(r, bulk.MANAGER)
                  and r.load(inbox) == CONSUMER, "USB and stage waiting")
    mask = {"prior": 0x2080, "flags": 0x106080, "both": 0x6080,
            "zero": 0x200}.get(profile, 0x102080)
    expected = [(FILE, CONSUMER, 0)] if status else []
    for ms in (120000, 180000, 300000):
        service(r, ms, bulk.IDLE)
        check_usb(r)
        if not success:
            stalled(r, int(late))
    signals = [("controller", PROP)]
    if success or late:
        signals.append(("completion", LINE_ID))
    v.require(visits == expected and seen == signals and r.load(SEQ+32) == mask
              and not any(timestamp(r, ALARM)) and r.load(semaphore(r, OWNER)+8) == int(success),
              "stage and power outcome before controls")
    # Independently inject a command and finally request an explicit task resume.
    late_driver(r, parked)
    v.require(visits == expected+[(BUILDER, bulk.IDLE, 2)] and r.load(SEQ+32) == mask,
              "only the driver ran")
    r.code.extend(RESUME_CODE)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(REGS[0], 2)
    until(r, RESUME, SWITCH)
    v.require(visits == expected+[(BUILDER, bulk.IDLE, 2), (RESUME, bulk.IDLE, 2)]
              and r.load(CURRENT) == bulk.MANAGER and not bulk.suspended(r, bulk.MANAGER)
              and r.load(bulk.DONE+8) == 1, "explicit selection only")
    return mask


def send_bits(r, bits):
    # Model the outside completions while retaining the live consumer stack.
    saved = r.cpu.context_save()
    for bit in bits:
        signal(r, bit)
    r.cpu.context_restore(saved)
    until(r, 0xfe0fceef, AGAIN-1)


def registration(mode):
    if mode == "seen":
        return []
    calls = [(LOG, (139, 5), 0), (0xfe4c3f74, (0,), 0), (0xfe4c3fc4, (), 0),
             (0xfe323e6c, (49, 25), int(mode == "skip"))]
    if mode in ("pool", "fallback"):
        calls.extend([(0xfe3f4360, (None, 25, 0, 0xfe49d34b, 0), 66),
                      (0xfe3f43f8, (None, 1), 70), (0xfe3f43f8, (None, 0), 71),
                      (0xfe3f4470, (None, 10), 72), (0xfe49b58c, (), 42),
                      (0xfe3f4508, (1024,), HEAP if mode == "pool" else 0)])
        if mode == "pool":
            calls.extend([(0xfe3f4288, (HEAP, 1024), POOL), (0xfe2e3050, (POOL,), 1024),
                          (LOG, (49, 1), 0)])
        calls.extend([(0xfe415994, (DRIVER+32, DRIVER+36), 0), (0xfe0f1570, (), 0),
                      (0xfe3f4528, (), 0)])
    calls.extend((addr, (), 0) for addr in (0xfe4c4086, 0xfe0f5a10, 0xfe418644, 0xfe416e5c,
                                            0xfe5dee48, 0xfe0fc88e, 0xfe5dff96, 0xfe41763a,
                                            0xfe0f5ee4))
    return calls


def chain(r, mode, reverse, missing=0):
    # A separate cold-start control. Never reinitialize a live USB manager.
    setup(r)
    state = begin(r, False, 80, 1)
    q, worker, visits, inbox = state[:4]
    saved = seed(r, inbox, True)
    for ms in range(10, 111, 10):
        pulse(r, ms, worker if ms == 110 else None, post=ms == 110)
    dispatch(r, q, worker, visits, *state[-1])
    r.cpu.context_restore(saved)
    until(r, 0xfe0fceef, AGAIN-1)
    calls, _, base = file_services(r, False, 0)
    until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 1), 0), *calls)
    v.require(r.load(SEQ+32) == 0x102080 and r.load(base+60) >> 16 == 2, "file stage")
    for ptr in (DRIVER, 0x32f34, 0x20dd0, 0xd209f000, 0xd20b0000, HEAP):
        page(r, ptr)
    r.cpu.mem_write(DRIVER, bytes(r.cpu.mem_read(0xfeeaa720+DRIVER-0x4000, 104)))
    r.store(0x4554, int(mode == "seen"))
    if mode == "existing":
        r.store(DRIVER+12, 1)
        r.store(DRIVER+24, 74)
    r.code.extend([(0xfe0f0aea, 0xfe0f0c60), (0xfe0f0f42, 0xfe0f11ae),
                   (0xfe5a8058, 0xfe5a8082), (0xfe310c78, 0xfe310cac), (0xfe49d5b0, 0xfe49d67a)])
    calls = [(LOG, (0x8b, 3), 0), (0xfe3f4278, (0x1800, 0, 0, 0, 0), 0),
             (0xfe0f5b54, (), 0), (0xfe0f5b66, (), 0), (0xfe17df76, (0xc3, 15, 0, 0), 0),
             (0xfe0f99be, (None, None, 1, COMPLETE, 0x400), 0), (0xfe0fa30c, (0xef, 13), 0),
             (0xfe12a000, (0x94, 21, COMPLETE, 0x800), 0), (0xfe12a7f2, (0x95, 22), 0),
             (0xfe17f92c, (20,), 0)]
    trace = []
    for site in (0xfe0f0aea, 0xfe0f0f42, 0xfe0f0b90, 0xfe310c78, 0xfe49d5b0, BUILDER):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: trace.append(pc), begin=site, end=site)
    file_bits = (0x100000, 0x2000, 0x80) if reverse else (0x80, 0x2000, 0x100000)
    send_bits(r, [bit for bit in file_bits if bit != missing])
    if missing in file_bits:
        v.require(r.load(SEQ+32) == missing and r.load(inbox+16) == 10 and not trace,
                  "no index two before file bits clear")
        return 0
    advance(r, AGAIN, 2, *calls)
    v.require(trace == [0xfe0f0aea] and r.load(SEQ+32) == 0xc00, "stage two only")
    later = (0x800, 0x400) if reverse else (0x400, 0x800)
    send_bits(r, [bit for bit in later if bit != missing])
    if missing in later:
        v.require(r.load(SEQ+32) == missing and r.load(inbox+16) == 10 and trace == [0xfe0f0aea],
                  "no USB registration before both follow-up bits clear")
        return 0
    calls = [(addr, (), 0) for addr in SERVICES]
    ptr = ENVELOPES+96
    calls.extend([(0x10ea, (16,), ptr), *registration(mode), (LOG, (0, 2), 0),
                  (LOG, (0, 3), 0), (0xfe0f6fb0, (0x1f00000, 0x100000, 0x1e00000, 0x100000), 0)])
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p, _, _ in calls)]
    until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 3), 0), *calls)
    expected = [0xfe0f0aea, 0xfe0f0f42, 0xfe0f0b90]
    if mode != "seen":
        expected.append(0xfe310c78)
    if mode not in ("seen", "skip"):
        expected.append(0xfe49d5b0)
    handle = {"existing": 74, "skip": 0, "seen": 0}.get(mode, 72)
    v.require(trace == expected and r.load(SEQ+28) == 4 and r.load(SEQ+32) == 0x80
              and r.load(DRIVER+24) == handle and r.load(base+60) >> 16 == 3
              and r.load(FILE_BOX+72) == ptr and r.cpu.mem_read(ptr, 16) == words(FM, 3, COMPLETE, 0x80),
              "registration and remaining file wait")
    return handle


def exercise(r):
    handoff(r, 2, True, 3)


def sweep(rom):
    for mode in ("pool", "fallback", "existing", "skip", "seen"):
        for reverse in (False, True):
            handle = chain(Replay(rom), mode, reverse)
            print("PASS: registration", mode, reverse, handle)
    for missing in (0x80, 0x2000, 0x100000, 0x400, 0x800):
        for reverse in (False, True):
            chain(Replay(rom), "pool", reverse, missing)
            print("PASS: withheld", hex(missing), reverse)
    for stage in STAGES:
        for profile in CASES:
            mask = trial(Replay(rom), stage, profile)
            print("PASS: stage recovery", stage, profile, hex(mask), "explicit only")


if __name__ == "__main__":
    run("v850", exercise, [], "64 error-status handoffs with earlier registration and both flags set")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
