# SPDX-License-Identifier: GPL-2.0-or-later
"""V900. Let a blocked property worker preempt the sequencer on real sends."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_startup_stage_consumer import CONSUMER, append
from test_startup_stage_file_completion import (AGAIN, COMPLETE, COUNT, FILE, FILE_CODE, FILE_STATE,
                                                FM, KEY, LOG, LOG3, NEXT, PROP, REGS, Replay, SEQ,
                                                body, bulk, depth, enter, park, prepare, receive,
                                                services, stage_calls, start, until)
from test_startup_stage_property_delivery import (ALLOC, FREE, MACHINE, MAIL, READ, RECORDS, SYNC,
                                                  TOKENS, group_zero, LOOKUP)
from test_startup_stage_service_fifo import (CALL, CURRENT, PICK, PM_ENTRY, REG, SWITCH, WORK,
                                             slot, words)
from test_startup_usb_priority_ties import order
from test_usb_replay import bundle, v, verify_v33


def defaults(r, extra):
    # The other subscribers are service boundaries in this scheduler control.
    # The FileMgr registration starts on empty buckets and uses native lookup.
    packet = REG+256
    steps = [(ALLOC, (12+37*12,), TOKENS), (LOG, (0x24, 3, None, TOKENS), 0)]
    keys = []
    r.code.extend([*LOOKUP, (READ, READ+2)])
    for i in range(37):
        key = r.load(packet+16+4*i)
        steps.append((ALLOC, (36,), RECORDS+64*i))
        if key >= 0x80000000:
            continue
        if key == 2 and not extra:
            steps.extend([(LOG, (2, 6), 0), (LOG, (None, 6, None, key), 0)])
        elif key == SYNC:
            steps.extend([LOG3, (0xfe46ebce, (FM+0x70, None), 0)])
        else:
            steps.append((0x10ea, (16,), MAIL+16*len(keys)))
            keys.append(key)
    v.require(body(r, [*steps, (FREE, (packet,), 0)]) == MACHINE
              and r.load(FM+56) == TOKENS and depth(r, FILE) == len(keys) == 21+extra
              and keys[17] == KEY, "count sent before file startup posts")
    posts = []
    for i, key in enumerate(keys):
        ptr = MAIL+16*i
        value = r.load(ptr+12)
        v.require(r.load(value-8) == key and (key != KEY or value == COUNT), "page pointer")
        posts.append((ptr, (FM, 1, key, value)))
    return posts


def trial(r, index, extra):
    inbox = start(r)
    calls, messages = stage_calls(r)
    saved = r.cpu.context_save()
    prepare(r, index)
    if extra:
        group_zero(r)
    # The receiver is already waiting when stage one runs. No manual switch
    # occurs between sends. Notification and receive paths restore both stacks.
    append(r, PROP, 20)
    Replay.call(r, PICK, (), PROP)
    r.store(CURRENT, PROP)
    until(r, enter(r, PROP), SWITCH)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(slot(r, PROP)) == PROP and r.load(CURRENT) == bulk.IDLE, "blocked property")
    append(r, CONSUMER, 25)
    Replay.call(r, PICK, (), CONSUMER)
    r.store(CURRENT, CONSUMER)
    r.cpu.context_restore(saved)
    turns, bits = [], []
    r.cpu.hook_add(UC_HOOK_CODE, lambda *_: turns.append(r.load(CURRENT)), begin=SWITCH, end=SWITCH)
    r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, *_: bits.append(cpu.reg_read(REGS[0])),
                   begin=COMPLETE-1, end=COMPLETE-1)
    pc = AGAIN
    calls.insert(0, (LOG, (0, 5, None, None, 1), 0))
    posts = []
    for i, (ptr, args) in enumerate(messages[:4]):
        cut = calls.index((0x10ea, (16,), ptr))+1
        until(r, pc, CALL, *calls[:cut], (0x1284, (ptr,), 0))
        calls = calls[cut:]
        v.require(turns == [PROP, CONSUMER]*i+[PROP] and not depth(r, PROP)
                  and tuple(r.cpu.reg_read(reg) for reg in REGS) == args
                  and r.cpu.mem_read(ptr, 16) == words(*args), "direct property handoff")
        if i == 1:
            # The file task has been constructed. Supply a ready record at
            # its original priority, behind the sequencer on the same row.
            active = r.cpu.context_save()
            append(r, FILE, WORK[FILE][2])
            r.cpu.context_restore(active)
            order(r, CONSUMER, FILE)
            posts = defaults(r, extra)
        else:
            code = r.code
            r.code = [(a, b) for a, b in code if not a <= PM_ENTRY-1 < b]
            until(r, CALL+1, 0x250a, (PM_ENTRY-1, args, 0))
            r.code = code
        pc = NEXT
    until(r, pc, 0xfe0fceee, *calls)
    v.require(turns == [PROP, CONSUMER]*4 and depth(r, FILE) == 23+extra
              and r.load(SEQ+32) == 0x102080, "four preemptions before file dispatch")
    until(r, 0xfe0fceef, SWITCH)
    r.code.extend(FILE_CODE)
    pc = enter(r, FILE)
    for ptr, args in posts+messages[4:]:
        receive(r, FILE, pc, ptr, args)
        v.require(body(r, services(r, args)) == FILE_STATE, "FileMgr return")
        pc = NEXT
    park(r, FILE, bulk.IDLE)
    # The last two turns stop at SWITCH before its hook. enter and park
    # check the selected FileMgr and idle records at those boundaries.
    v.require(turns == [PROP, CONSUMER]*4 and bits == [0x80, 0x2000]
              and r.load(SEQ+32) == 0x100000 and r.load(inbox) == CONSUMER,
              "only the external peer remains")


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for page in range(16):
        for extra in (False, True):
            trial(Replay(rom), page, extra)
            print("PASS: preemption", page, extra, "four wakes, peer pending")
