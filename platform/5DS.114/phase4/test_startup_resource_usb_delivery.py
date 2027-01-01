# SPDX-License-Identifier: GPL-2.0-or-later
"""V781–790. Run storage-triggered completion on the restored worker stack."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE

from test_services import REGS, Replay
from test_startup_calculation import BODY, FIELD, LOG, PROPERTIES, STORAGE
from test_startup_inventory import COUNT as INVENTORY, EXTRA, META, SLOTS, SUM_LOG
from test_startup_notification import CALC, LIST
from test_startup_presence import Presence, expected_pixels, stock
from test_startup_reboot_clock import CLOCK, TIMER, VECTOR, page
from test_startup_reentry import OUTPUT
from test_startup_resource import INIT, SIGNAL
from test_startup_resource_peer_order import INCOMING
from test_startup_resource_power_clock import (ACTION, COUNT, CURRENT, DEFER, GATE, MSG, OBJECT,
                                               PICK, PRIORITY, RESOURCE, SLOT, STAGE, START,
                                               SWITCH, TASK, UC_ARM_REG_SP, WORK_TOP, append,
                                               bulk, configure, consume, dispatch, init, mask,
                                               park_worker, pulse, queue, until, words)
from test_startup_resource_publication import RESULT
from test_startup_resource_ready_gate import BASE, PROPERTY, READY, RECORD, install, record
from test_startup_resource_supervision import COMPLETE, DATA, INBOX, POST, SEQ
from test_usb_replay import bundle, run, v, verify_v33

PUBLISH = 0xfe466168


def inputs(r, partial, units):
    install(r)
    for ptr in (LIST, SLOTS, EXTRA, OUTPUT):
        page(r, ptr)
    r.store(OBJECT+12, OUTPUT)
    r.code.extend([*CALC, *INVENTORY, *(x for x in BODY if x[0] != PUBLISH),
                   (0xfe141d4a, 0xfe141d4e), (0xfe1428b6, 0xfe1428d8),
                   (INCOMING-1, 0xfe414b1e), (0xfe1442ba, 0xfe1442cc),
                   (COMPLETE-1, 0xfe0f15c6), (0xfe0fcff6, 0xfe0fd098), (POST, POST+4)])
    for i in range(6):
        r.cpu.mem_write(SLOTS+8*i, words(0x425cec00+i*0xc0000, 0xffffffff))
    r.store(META+16, 2)
    r.store(EXTRA, 1)
    r.store(LIST+12, LIST+32)
    for i, category in enumerate((0, 7, 9)):
        node = LIST+32*(i+1)
        r.store(node+24, category)
        r.store(node+4, node+32 if i < 2 else LIST+8)
    r.cpu.mem_write(0xbaf8, bytes(r.cpu.mem_read(0xfeeaa720+0xbaf8-0x4000, 36)))
    r.store(0xbb14, 100)
    for i in range(8):
        r.store(OBJECT+0x48+4*i, PROPERTIES+16*i)
    for i in range(3):
        obj = STORAGE+256*i
        r.store(OBJECT+16+4*i, obj)
        r.cpu.mem_write(obj, words(r.load(0xfe9f07a4), 0x3f, int(i != 0)))
    r.cpu.mem_write(STORAGE+12, words(units, 1024))
    r.cpu.mem_write(STORAGE+28, words(100, 1, 1, 128))
    for offset, value in ((0x384, SLOTS), (0x88, META), (0x80, LIST), (0xe0, 100),
                          (0x1b0, 2400), (0x1bc, 1), (0xd0, 8192), (0x364, 4096),
                          (0x1d8, 20), (0xb8, COMPLETE), (0xbc, 0x200)):
        r.store(OBJECT+offset, value)
    target = r.load(0x5d50)+11*44
    queue(r, target, 10, DATA)
    r.store(0x46bc, 12)
    r.store(0x4520, SEQ)
    for offset, value in ((0, r.load(0xfe744388)), (12, INBOX), (24, 6), (28, 1),
                          (32, 0x208 if partial else 0x200)):
        r.store(SEQ+offset, value)
    return target


def begin(r, partial=False, units=80, status=1):
    q = configure(r)
    target = inputs(r, partial, units)
    visits, records = [], []

    def copy(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    def publish(handle, ptr, size, flag):
        records.append(((handle-PROPERTIES)//16, r.load(ptr)))
        return 0

    def observe(cpu, pc, size, data):
        if pc == ACTION:
            visits.append(r.load(CURRENT))
        if pc == 0xfe141d4e:
            r.pending.extendleft(reversed([
                SUM_LOG, (0xfe15279e, (OBJECT,), 0),
                (0xfe3f44e8, (None, OBJECT+0x244, 5), copy),
                (0xfe3f44f0, (10000, 0, 100, 0), 100)]))
        if pc in (0xfe14277c, 0xfe1427c2, 0xfe141786):
            r.pending.appendleft((LOG, (0x44, 3), 0))
        if pc == 0xfe1428cc:
            v.require(r.load(CURRENT) == RESOURCE and cpu.reg_read(REGS[0]) == 0x200
                      and cpu.reg_read(REGS[3]) == COMPLETE, "live resource callback")

    for site in (ACTION, 0xfe141d4e, 0xfe14277c, 0xfe1427c2, 0xfe141786, 0xfe1428cc):
        r.cpu.hook_add(UC_HOOK_CODE, observe, begin=site, end=site)
    Replay.call(r, STAGE, (TASK, OBJECT, INIT, 0, 0), 0, (0x10ea, (16,), MSG))
    r.store(RECORD+32, 0x36)
    Replay.call(r, INCOMING, (RECORD+32,), None, (0xfe3f44c8, (RECORD+32,), 0),
                (0x10ea, (16,), MSG+16))
    calls = record(r, 0, status)
    Replay.call(r, STAGE, (TASK, OBJECT, PROPERTY, RECORD, 0), 0, (0x10ea, (16,), MSG+32))
    append(r, RESOURCE, PRIORITY)
    Replay.call(r, PICK, (), RESOURCE)
    r.store(CURRENT, RESOURCE)
    r.cpu.reg_write(UC_ARM_REG_SP, WORK_TOP)
    r.cpu.reg_write(REGS[0], TASK)
    r.cpu.ctl_remove_cache(SWITCH, SWITCH+4)
    steps = consume(MSG+32)
    steps[2:2] = calls
    until(r, START, SWITCH, *consume(MSG), *consume(MSG+16), *steps)
    worker = park_worker(r, q)
    v.require(visits == [RESOURCE] and r.load(COUNT) == 1 and not r.load(GATE)
              and r.load(DEFER) and r.load(READY) == status and r.load(SLOT+28) == 6
              and r.load(FIELD) == COMPLETE and (r.load(target+16) >> 16) == 0, "one request")
    expected = RESULT if units == 80 else [(3, 10), (4, 0xffffffff), (5, 0xffffffff),
                                          (1, 4), (0, 10)]
    if status == 2:
        expected = [(3, 0xffffffff), (4, 0xffffffff), (5, 0xffffffff), (1, 8), (0, 0xffffffff)]
    steps = [(PUBLISH, (PROPERTIES+16*i, None, 4, 0), publish) for i, _ in expected]
    return q, worker, visits, target, records, (expected if status else []), (
        [*steps, *SIGNAL] if status else [])


def check(r, state, partial):
    q, _, visits, target, records, expected, _ = state
    ready = bool(expected)
    post = ready and not partial
    v.require(visits == [RESOURCE, RESOURCE] and r.load(q) == RESOURCE
              and (not ready or r.load(OUTPUT) == 0xc0003)
              and records == expected and r.load(FIELD) == (0 if ready else COMPLETE)
              and r.load(SEQ+32) == ((8 if partial else 0) | (0 if ready else 0x200))
              and r.load(target+16) >> 16 == int(post) and r.load(DATA) == int(post),
              "actual calculation and stage result")


def trial(r, partial=False, units=80, status=1):
    init(r, bulk.IDLE)
    mask(r, False)
    append(r, bulk.IDLE, 31)
    r.store(0x5d50, 0x101000)
    state = begin(r, partial, units, status)
    q, worker, visits = state[:3]
    r.store(VECTOR+8*TIMER, 0xfe0f786f)
    r.store(CLOCK, 0)
    r.store(CLOCK+4, 0)
    for ms in range(10, 221, 10):
        wake = ms == 110
        pulse(r, ms, worker if wake else None, post=wake)
        if wake:
            dispatch(r, q, worker, visits, *state[-1])
            check(r, state, partial)
    check(r, state, partial)
    v.require(not r.load(COUNT) and r.load(GATE), "quiet second interval")


def exercise(r):
    trial(r)


def producers(data):
    # Use the values written by the V47 drive and FileMgr replay. The
    # handoff between replays is explicit. Neither clock determines the other.
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for name, code in (("absent", 0), ("mounted", 1), ("retry", 1), ("error", 2)):
        for pool in (False, True):
            class Probe(Presence):
                scenario, timing = name, "early"

            producer = Probe(data, packets, False, pool, True, 14, "last")
            values = [word for key, word in producer.writes if key == BASE]
            v.require(values == [code], "drive publication")
            producer.finish_start(pixels)
            for partial in (False, True):
                for units in (48, 80):
                    trial(Replay(data[0]), partial, units, values[0])
            print("PASS: FileMgr", name, pool, values[0], "four worker schedules")


def sweep(rom):
    for partial in (False, True):
        for units in (48, 80):
            for ready in (False, True):
                trial(Replay(rom), partial, units, ready)
                print("PASS: restored worker", partial, units, ready)


if __name__ == "__main__":
    run("v790", exercise, [], "64 restored storage workers through the resource completion callback")
    data = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)
    sweep(data[0])
    producers(data)
