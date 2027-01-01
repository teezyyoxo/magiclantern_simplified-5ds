# SPDX-License-Identifier: GPL-2.0-or-later
"""V881–890. Join file, peer and stage-two clients through the next FileMgr wait."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_barrier import A, AFTER_FIRST, B, CODE, DRIVER, SUBMIT, Barrier
from test_startup_later import PACKET, SERVICES
from test_startup_services import STAGE
from test_startup_stage_consumer import CONSUMER, append
from test_startup_stage_file_completion import (AGAIN, COMPLETE, FILE, FILE_STATE, FM, LOG,
                                                LOG3, MATCH, REGS, Replay, SEQ, SET,
                                                body, depth, drain, park, post, start,
                                                transport, until)
from test_startup_stage_handoff import CURRENT, PICK, PM_BOX, SWITCH, Services, page, words
from test_startup_stage_service_fifo import CALL, slot
from test_startup_stage_usb_queue import DRIVER as USB
from test_startup_stage_usb_recovery import HEAP, registration
from test_usb_replay import bundle, run, v, verify_v33

ENV, END = 0x33f400, 0xfe0fceee
LOCK = (0xfe3f4440, 0xfe3f4448)


def arrival(r):
    # The outside response time is supplied. Execute the actual rendezvous.
    r.code.extend([(0xfe0efcf8, 0xfe0efd1e), (0xfe3f3daa, 0xfe3f3db4)])
    v.require(r.load(0xfe0f0754) == 0xfe0efcf9 and r.load(0x4544) == 1, "peer callback")
    pending = r.load(SEQ+32)
    Replay.call(r, r.load(0xfe0f0754), (), None, *MATCH)
    v.require(r.load(SEQ+32) == pending ^ 0x100000, "peer bit only")


class Clients(Services):
    registration = Barrier.registration
    services_two = Barrier.services_two
    deliver = Barrier.deliver

    def __init__(self, r, mode):
        super().__init__(r)
        self.r, self.load, self.store = r, r.load, r.store
        self.no400, self.no800 = mode == "no400", mode == "no800"
        self.lookup = mode == "lookup"
        self.messages = []
        self.sent = 0

    def capture(self, task, owner, event, callback, bit):
        self.messages.append((owner, event, callback, bit))
        return 0

    def calls(self, services):
        # Bound the two new registration posts, retaining the actual task
        # pointer. Record requests at the separate client submit service.
        for pc, args, result in services:
            if pc == STAGE:
                yield STAGE, (PM_BOX, *args[1:]), result
                self.sent += 1
            elif pc == 0xfe46a386 and self.lookup:
                yield LOG, (2, 6), 0
            elif pc == 0xfe23ab58 and self.lookup:
                # No downstream interpretation of absent provider values.
                yield pc, (), 0
            elif pc not in LOCK:
                yield pc, args, self.capture if pc == SUBMIT else result

    def call(self, entry, args, expected, *services, limit):
        saved = self.cpu.context_save()
        Replay.call(self.r, entry, args, expected, *self.calls(services), limit=limit)
        self.cpu.context_restore(saved)


def stage_two(r, inbox, mode):
    clients = Clients(r, mode)
    page(r, 0xc000)
    r.code.extend(CODE)
    code = r.code
    bounded = (STAGE,) if clients.lookup else (STAGE, 0xfe46a386)
    r.code = [(a, b) for a, b in code if not any(a <= pc < b for pc in bounded)]
    results = []
    lookup_hooks = []
    if clients.lookup:
        for ret in (0xfe1ab6f2, 0xfe1ab6fe, 0xfe1ab708, 0xfe1ab712, 0xfe1ab71e):
            lookup_hooks.append(r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, *_:
                                results.append(cpu.reg_read(REGS[0])), begin=ret, end=ret))
    r.store(0x499c, DRIVER)
    r.store(DRIVER+20, 0x91)
    observed = []

    def callback(cpu, pc, size, data):
        observed.append((cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(REGS[0]), r.load(SEQ+32)))

    hook = r.cpu.hook_add(UC_HOOK_CODE, callback, begin=COMPLETE-1, end=COMPLETE-1)
    until(r, END+1, AGAIN-1)
    calls = [(LOG, (0, 5, None, None, 2), 0), *clients.calls(clients.services_two())]
    entry = AGAIN
    if mode == "first":
        cut = next(i for i, call in enumerate(calls) if call[0] == SUBMIT)+1
        until(r, entry, AFTER_FIRST, *calls[:cut])
        v.require(r.load(SEQ+32) == 0xc00 and not r.load(0x49dc), "first submission")
        clients.deliver()
        entry, calls = AFTER_FIRST+1, calls[cut:]
    until(r, entry, END, *calls)
    if mode in ("last", "no800", "lookup"):
        clients.deliver()
    r.cpu.hook_del(hook)
    for handle in lookup_hooks:
        r.cpu.hook_del(handle)
    v.require(results == ([1]*5 if clients.lookup else []), "client lookup results")
    r.code = code
    issued, expected = [], []
    if not clients.no400:
        issued.append((A, 0, COMPLETE, 0x400))
        if mode != "held":
            expected.append((0xfe1ab751, 0x400))
    if not clients.no800:
        issued.append((B, 0, 0, 0))
        expected.insert(int(mode == "first"), (0xfe129fdd, 0x800))
    mask, history = 0xc00, []
    for caller, bit in expected:
        history.append((caller, bit, mask))
        mask ^= bit
    v.require(clients.sent == len(issued) and clients.messages == issued and observed == history and r.load(SEQ+32) == mask
              and r.load(SEQ+28) == 3 and r.load(inbox+16) >> 16 == int(mask == 0),
              "index two ownership")
    return mask


def preserve_file(r):
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    lr = r.cpu.reg_read(UC_ARM_REG_LR)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(FILE+80) == sp-64 and r.load(sp-12) == lr, "FileMgr receive frame")
    return lr-1, sp


def stage_three(r, inbox, frame, existing=False):
    for ptr in (USB, 0x32f34, 0x20dd0, 0xd209f000, 0xd20b0000, HEAP):
        page(r, ptr)
    if not existing:
        r.cpu.mem_write(USB, bytes(r.cpu.mem_read(0xfeeaa720+USB-0x4000, 104)))
    original = r.load(USB+24)
    r.store(0x4554, 0)
    r.code.extend([(0xfe0f0b90, 0xfe0f0c60), (0xfe0f0f42, 0xfe0f11ae),
                   (0xfe5a8058, 0xfe5a8082), (0xfe310c78, 0xfe310cac),
                   (0xfe49d5b0, 0xfe49d67a), (0xfe31eb56, 0xfe31ec1a),
                   (0xfe31c44c, 0xfe31c47a)])
    calls = [(addr, (), 0) for addr in SERVICES]
    calls.extend([(0x10ea, (16,), ENV), *registration("existing" if existing else "pool"),
                  *MATCH, (0xfe0f6fb0, (0x1f00000, 0x100000, 0x1e00000, 0x100000), 0)])
    original_code = r.code
    r.code = [(a, b) for a, b in original_code if not any(a <= pc < b for pc, _, _ in calls)]
    saved = r.cpu.context_save()
    append(r, CONSUMER, 25)
    Replay.call(r, PICK, (), CONSUMER)
    r.store(CURRENT, CONSUMER)
    r.cpu.context_restore(saved)
    until(r, END+1, AGAIN-1)
    until(r, AGAIN, END, (LOG, (0, 5, None, None, 3), 0), *calls)
    r.code = original_code
    v.require(r.load(CURRENT) == CONSUMER and r.load(SEQ+32) == 0x80 and r.load(SEQ+28) == 4
              and r.load(USB+24) == (original if existing else 72)
              and not depth(r, FILE) and not r.load(slot(r, FILE))
              and r.cpu.mem_read(ENV, 16) == words(*PACKET), "event three handoff")
    until(r, END+1, SWITCH)
    v.require(r.load(CURRENT) == FILE and r.load(inbox) == CONSUMER, "file turn")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "restored file stack")
    until(r, frame[0]+1, CALL, (0x1284, (ENV,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == PACKET, "later file event")
    steps = [LOG3, (SET, (0x80060000, FM+0x160, 4), 0),
             (0xfe5ae67c, (14, None, FM+0x8c), 0), (0xfe49347a, (), 0), (0xfe31ee00, (FM,), 0),
             *MATCH]
    visits = []
    hook = r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, *_: visits.append(
        (cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(REGS[0]))), begin=COMPLETE-1, end=COMPLETE-1)
    v.require(body(r, steps) == FILE_STATE and visits == [(0xfe31ec17, 0x80)]
              and r.load(FILE_STATE+28) == 3 and not r.load(SEQ+32)
              and r.load(FM+64) == 0x80 and not r.load(inbox), "later 0x80 only")
    r.cpu.hook_del(hook)
    park(r, FILE, CONSUMER)
    until(r, SWITCH+1, 0xfe0fce98)
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+4) == 4
              and r.load(inbox+16) == 10, "consumer received index four")


def trial(r, position=0, peer="after", mode="last", index=15):
    inbox = start(r)
    deliveries = post(r, index, position)
    saved = r.cpu.context_save()
    if peer == "before":
        arrival(r)
    drain(r, deliveries, position)
    frame = preserve_file(r)
    if peer == "after":
        arrival(r)
    r.cpu.context_restore(saved)
    expected = (0x100000 if peer == "missing" else 0) | (0x80 if position == 2 else 0)
    v.require(r.load(SEQ+32) == expected and r.load(inbox+16) >> 16 == int(not expected),
              "index one prerequisites")
    if expected:
        return 1, expected
    mask = stage_two(r, inbox, mode)
    if mask:
        return 2, mask
    stage_three(r, inbox, frame)
    return 4, 0


def exercise(r):
    transport(r, 1, False, "prop")

def sweep(rom):
    for peer in ("before", "after", "missing"):
        for position in range(3):
            modes = ("last",) if position == 2 or peer == "missing" else (
                "first", "last", "lookup", "held", "no400", "no800")
            for mode in modes:
                stage, mask = trial(Replay(rom), position, peer, mode)
                print("PASS: chain", position, peer, mode, stage, hex(mask))


if __name__ == "__main__":
    run("v890", exercise, [], "64 property-first scheduler controls with both service queues ready")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
