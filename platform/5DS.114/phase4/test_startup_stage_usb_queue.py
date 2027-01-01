# SPDX-License-Identifier: GPL-2.0-or-later
"""V831–840. Compare an explicit 2 with the manager's own 24 on one FIFO."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_reboot_clock import until
from test_startup_stage_handoff import BUILDER
from test_startup_usb_dispatch import FREE, GIVE, NEXT
from test_startup_usb_gate_queue import (CLIENT, CURRENT, DECIDE, DECISION, DONE, DRIVER, HEAD,
                                         INFO, LOCK, MANAGER, OTHER, OUT, POST, PREFIX, PROGRAM,
                                         Q, QUEUE, RING, SWITCH, WAIT24, WORKER, order, origin,
                                         post, schedule, separate, start)
from test_startup_usb_gate_ready import RESULT, resume
from test_startup_usb_gate_replay import REPORT, state
from test_startup_usb_gate_return import interrupt
from test_startup_usb_gate_wake import PIN, RELEASE, SEND, SLEEP, STACK, UC_ARM_REG_SP
from test_usb_replay import bundle, run, v, verify_v33

CONTROL, RECEIVE, LOOP = OUT+64, 0xfe49d34b, 0xfe49d358
PROFILES = {"manager": (24,), "ahead": (2, 24), "behind": (24, 2)}
ORDERS = ("first", "between", "last", "return")


def insert(r):
    saved = r.cpu.context_save()
    separate(r, BUILDER+1, (2, 0, 0), [(0xfe3f4508, (12,), CONTROL)])
    r.cpu.context_restore(saved)
    v.require([r.load(CONTROL+i) for i in (0, 4, 8)] == [2, 0, 0], "explicit command")


def pending(r, profile):
    start(r)
    schedule(r)
    r.store(DRIVER+24, OTHER)
    r.cpu.mem_write(QUEUE, bytes(44))
    r.store(QUEUE+16, 10)
    r.store(QUEUE+20, RING)
    r.store(QUEUE+36, 0x10000)
    r.code.append((POST, POST+4))
    if profile == "ahead":
        insert(r)
    until(r, DECIDE+1, WAIT24, DECISION, *PREFIX, INFO, post(r, 24)[0])
    if profile == "behind":
        insert(r)
    items = PROFILES[profile]
    v.require(r.load(QUEUE+16) >> 16 == len(items) and r.load(OUT) == 24 and
              [r.load(RING+4*i) for i in range(len(items))] ==
              [OUT if n == 24 else CONTROL for n in items], "command order")
    until(r, WAIT24+1, SWITCH, origin(r), (PROGRAM, (15, 0), 0))
    v.require(r.load(CURRENT) == WORKER and r.load(Q) == CLIENT and r.load(DONE) == MANAGER
              and r.load(HEAD) == MANAGER+40 and not r.load(LOCK+8), "active wait")
    manager = r.cpu.context_save()
    r.store(PIN, 0)
    r.store(DRIVER+48, RING)
    r.code.extend([(RECEIVE-1, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc), (GIVE, GIVE+10)])
    r.code = [(a, b) for a, b in r.code if not a <= SLEEP < b]
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    return manager


def trial(r, profile, timing):
    manager = pending(r, profile)
    v.require(r.load(DONE+12) == 1, "one setup credit maximum")
    items = PROFILES[profile]
    expired = timing == "first"
    for i, item in enumerate(items):
        if i:
            until(r, NEXT+1, LOOP)
        ptr = OUT if item == 24 else CONTROL
        until(r, LOOP+1 if i else RECEIVE, SEND, (FREE, (ptr,), 0), (0xfe49cdc4, (), 0),
              (0xfe311b20, (), 0), (0xfe49cc24, (), 0), (0xfe311b44, (), 0), (SLEEP, (20,), 0))
        v.require(r.load(QUEUE+16) >> 16 == len(items)-i-1, "native dequeue")
        if i == 0 and expired:
            interrupt(r)
        if timing == "between" and len(items) == 1:
            interrupt(r, 14999)
            v.require(r.load(DONE) == MANAGER, "one millisecond before expiry")
        if item == 24:
            until(r, SEND+1, RELEASE)
            v.require(not r.load(LOCK+8), "setup precedes unlock")
            until(r, RELEASE+1, NEXT)
        else:
            until(r, SEND+1, NEXT)
        v.require(not r.load(DONE) and r.load(DONE+8) == int(bool(i) or expired)
                  and r.load(LOCK+8) == int(24 in items[:i+1]), "completion versus lock")
        if (i == 0 and len(items) == 2 and timing == "between") or (i+1 == len(items) and timing == "last"):
            interrupt(r)
        order(r, WORKER, MANAGER)
    until(r, NEXT+1, SWITCH)
    v.require(r.load(CURRENT) == MANAGER and r.load(QUEUE) == WORKER and r.load(Q) == CLIENT
              and r.load(LOCK+8) == 1, "worker sleeps and manager runs")
    resume(r, manager, 9 if expired else 0)
    if expired:
        until(r, RESULT+1, REPORT)
    v.require(r.load(DONE+8) == int(len(items) > 1 or expired) and state(r) == (0, 0, 0, 0),
              "remaining setup count and unpublished manager state")
    credits = r.load(DONE+8)
    if not expired:
        follow(r, credits)
    return credits


def follow(r, credits):
    # Isolate the optional command 27 wait. Supply the selector only after
    # the command 24 result is fixed, with the worker asleep in receive.
    r.store(DRIVER+28, 1)
    ptr = OUT+128
    until(r, RESULT+1, 0xfe49d940, (0xfe3f4508, (12,), ptr))
    v.require(r.load(CURRENT) == MANAGER and r.load(QUEUE+16) == 10
              and r.load(STACK-8192-32) == ptr and r.load(ptr) == 27
              and r.load(DONE+8) == credits, "direct handoff of command 27")
    if credits:
        until(r, 0xfe49d941, 0xfe49d948)
        v.require(not r.cpu.reg_read(REGS[0]) and not r.load(DONE+8) and not r.load(HEAD)
                  and r.load(CURRENT) == MANAGER, "credit consumed before worker ran")
    else:
        until(r, 0xfe49d941, SWITCH, origin(r), (PROGRAM, (15, 0), 0))
        v.require(r.load(CURRENT) == WORKER and r.load(DONE) == MANAGER
                  and r.load(HEAD) == MANAGER+40, "wait for command 27")


def exercise(r):
    trial(r, "ahead", "between")


def sweep(rom):
    for profile in PROFILES:
        for timing in ORDERS:
            credits = trial(Replay(rom), profile, timing)
            print("PASS: FIFO", profile, timing, credits)


if __name__ == "__main__":
    run("v840", exercise, [], "64 controlled command 2 deliveries before the manager command 24")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
