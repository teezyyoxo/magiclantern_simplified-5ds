# SPDX-License-Identifier: GPL-2.0-or-later
"""V861–870. Run the four queued registrations and the FileMgr subscriber."""
from collections import deque
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC

from test_startup_defaults import KEY, LOG3, SYNC
from test_startup_heap import ALLOC, FREE, LISTS, TABLE, WORKER
from test_startup_lookup import COUNT, HEAD, LOOKUP, PAGE, PROVIDER, READ, SUBSCRIBER
from test_startup_stage_service_fifo import (AGAIN, CALL, FILE, FM, LOG, NEXT, PM,
                                              PROP, REG, REGS, Replay, SEQ, depth, enter,
                                              install, page, park, pick, receive, start, until, words)
from test_usb_replay import bundle, run, v, verify_v33

MACHINE, FILE_STATE, TOKENS, RECORDS = 0x33d000, 0x33d040, 0x33d100, 0x33e000
MAIL = 0x33f000
KEY2 = MAIL+0x800
COUNTS = (11, 37, 4, 6)
SLOTS = (0x4528, FM+56, 0x451c, 0x4914)


def prepare(r, index):
    for address in (LISTS, 0xa2c8, MACHINE, RECORDS, MAIL, PROVIDER, PAGE, PAGE+4096):
        page(r, address)
    r.code.extend([*WORKER, (0xfe3509ec, 0xfe350a4c), (0xfe34d592, 0xfe34d6cc),
                   (0xfe34ff1a, 0xfe35008a), (0xfe0f039a, 0xfe0f03a0),
                   (0xfe0f03fc, 0xfe0f0402), (0xfe5a7d10, 0xfe5a7dc6),
                   (0xfe31c408, 0xfe31c424), (0x2338, 0x23f8)])
    Replay.call(r, 0xfe3509ed, (0,), MACHINE, (0x10ea, (32,), MACHINE), limit=2000)
    v.require(r.load(MACHINE+16) == TABLE and r.load(MACHINE+20) == 27
              and all(r.load(p) == r.load(p+4) == p for p in range(LISTS, LISTS+624, 8)),
              "empty property buckets")
    r.store(PM+8, MACHINE)
    r.store(PM+28, 0xffffffff)
    r.store(HEAD+4, PROVIDER+40)
    r.store(PROVIDER+44, HEAD)
    r.store(PROVIDER+48, 1)
    r.store(PROVIDER+52, 0x2000000)
    r.store(PROVIDER+24, PAGE)
    r.cpu.mem_write(PAGE, bytes(r.cpu.mem_read(0xfff80000+8192*index, 8192)))
    v.require(r.load(PAGE+4) == 0x1264 and r.load(COUNT-8) == KEY and r.load(COUNT) <= 9999,
              "candidate page")
    r.store(KEY2, 0)


def stage_calls(r, prior=False, gates=0):
    calls, messages = install(r, prior, gates)
    i = calls.index((0xfe31c408, (), 0x158))
    calls[i] = (0x10ea, (32,), FILE_STATE)
    return calls, messages


def body(r, calls):
    # The property lookup walks variable-length records. Bound the whole dispatch
    # and verify that all expected services are consumed before the loop repeats.
    r.pending = deque(calls)
    r.cpu.ctl_remove_cache(0x250a, 0x2514)
    r.cpu.emu_start(CALL+1, 0x250a, count=300000)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == 0x250a and not r.pending, "worker return")
    return r.cpu.reg_read(REGS[0])


def group_zero(r):
    # Controlled second provider with one four-byte group-zero entry.
    provider = PROVIDER+128
    r.store(PROVIDER+44, provider+40)
    r.store(provider+44, HEAD)
    r.store(provider+48, 1)
    r.store(provider+52, 0)
    r.store(provider+24, KEY2-32)
    r.cpu.mem_write(KEY2-32, words(0, 36, 0, 28, 0, 20, 2, 12, 0))


def registrations(r, messages, key2=False):
    records, queued, callbacks = {}, [], []
    pc = enter(r, PROP)

    def observe(cpu, address, size, data):
        callbacks.append(tuple(cpu.reg_read(reg) for reg in REGS))

    hook = r.cpu.hook_add(UC_HOOK_CODE, observe, begin=SUBSCRIBER, end=SUBSCRIBER)
    if key2:
        group_zero(r)
    r.code.extend(LOOKUP)
    for i, count in enumerate(COUNTS):
        packet, token = REG+i*256, TOKENS+i*512
        receive(r, PROP, pc, *messages[i])
        before = depth(r, FILE)
        steps = [(ALLOC, (12+12*count,), token)]
        if i == 1:
            steps.append((LOG, (0x24, 3, None, token), 0))
        if i == 1:
            r.code.append((READ, READ+2))
        for j in range(count):
            key = r.load(packet+16+4*j)
            if key not in records:
                records[key] = RECORDS+64*len(records)
                steps.append((ALLOC, (36,), records[key]))
            if key >= 0x80000000:
                continue
            if i != 1:
                def value(k, dst, length):
                    r.store(dst, KEY2)
                    r.store(length, 4)
                    return 0
                steps.append((READ, (key, None, None), value))
            if i != 1:
                steps.append((r.load(packet)-1, (key, 0, KEY2, 4), 0))
            elif key == 2 and not key2:
                steps.extend([(LOG, (2, 6), 0), (LOG, (None, 6, None, key), 0)])
            elif key == SYNC:
                steps.extend([LOG3, (0xfe46ebce, (FM+0x70, None), 0)])
            else:
                queued.append(key)
                steps.append((0x10ea, (16,), MAIL+16*(len(queued)-1)))
        v.require(body(r, [*steps, (FREE, (packet,), 0)]) == MACHINE, "registered")
        v.require(r.load(SLOTS[i]) == token and r.load(token) == count
                  and depth(r, FILE) == before+(len(queued) if i == 1 else 0), "token and posts")
        for j in range(count):
            key = r.load(packet+16+4*j)
            node = token+12+12*j
            v.require(r.load(records[key]) == key and r.load(records[key]+28) == node
                      and r.load(node+8) == token, "subscriber linked")
        pc = NEXT
    r.cpu.hook_del(hook)
    v.require(len(callbacks) == 22+key2 and len(queued) == 21+key2 and queued[17] == KEY,
              "file defaults")
    result = []
    for key, owner, ptr, size in callbacks:
        v.require(owner == FM and size == {SYNC: 16, 0x205001d: 48}.get(key, 4), "payload size")
        if key == 2:
            v.require(key2 and ptr == KEY2, "controlled group zero")
        else:
            v.require(PAGE+8 <= ptr < ptr+size <= PAGE+0x1264
                      and r.load(ptr-8) == key and r.load(ptr-4) == size+8, "lookup origin")
        if key != SYNC:
            envelope = MAIL+16*len(result)
            args = FM, 1, key, ptr
            v.require(queued[len(result)] == key and r.cpu.mem_read(envelope, 16) == words(*args),
                      "original pointer in FileMgr envelope")
            result.append((envelope, args))
    return result


def posted(r, index):
    start(r)
    calls, messages = stage_calls(r)
    saved = r.cpu.context_save()
    prepare(r, index)
    r.cpu.context_restore(saved)
    until(r, AGAIN, 0xfe0fceee, (LOG, (0, 5, None, None, 1), 0), *calls)
    v.require(r.load(FM+8) == FILE_STATE and not r.load(FILE_STATE+28), "cold FileMgr")
    return messages


def trial(r, index, key2):
    messages = posted(r, index)
    pick(r, (FILE, PROP), PROP)
    posts = registrations(r, messages, key2)
    park(r, PROP, FILE)
    v.require(depth(r, FILE) == 23+key2 and r.load(SEQ+32) == 0x102080
              and r.load(FM+64) == 0x80 and posts[17][1][3] == COUNT, "pending defaults")


def exercise(r):
    # Keep this menu's existing subscriber observations isolated. The complete
    # registration sweep uses fresh cold starts below.
    posted(r, 15)
    r.code.extend([*LOOKUP, (READ, READ+2)])
    Replay.call(r, READ+1, (KEY, KEY2+8, KEY2+12), 0, limit=20000)
    v.require(r.load(KEY2+8) == COUNT and r.load(KEY2+12) == 4, "count lookup")


def sweep(rom):
    for index in range(16):
        for key2 in (False, True):
            trial(Replay(rom), index, key2)
            print("PASS: registration page", index, "key2 control", key2, "posts", 21+key2)


if __name__ == "__main__":
    run("v870", exercise, [], "64 cold file setups with native count lookup")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
