# SPDX-License-Identifier: GPL-2.0-or-later
"""V871–880. Trace delivery of file defaults across initialize and prepare."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR

from test_startup_clients import HANDLERS
from test_startup_defaults import DRIVE, GIVE, LOG3, SET, TAKE
from test_startup_services import COMPLETE
from test_startup_stage_property_delivery import (AGAIN, COUNT, FILE, FILE_STATE, FM, KEY, LOG,
                                                  NEXT, PROP, REGS, Replay, SEQ, body,
                                                  depth, enter, park, pick, prepare, receive,
                                                  registrations, stage_calls, start, until)
from test_startup_stage_service_fifo import ENVELOPES, bulk, trial as transport
from test_usb_replay import bundle, run, v, verify_v33

MATCH = [(LOG, (0, 2), 0), (LOG, (0, 3), 0)]
FILE_CODE = [*HANDLERS, (0xfe31d786, 0xfe31da24), (0xfe31c67a, 0xfe31c80c),
             (0xfe31c80c, 0xfe31c810), (0xfe31c940, 0xfe31c944),
             (0xfe5adaf4, 0xfe5adb44), (0xfe5addc0, 0xfe5adec4),
             (0xfe31eada, 0xfe31eb56), (0xfe31c47a, 0xfe31c574),
             (0xfe4661f4, 0xfe466226)]
PAUSE = (0xfe0f0a5c, 0xfe5a8040, 0xfe0fceee)


def post(r, index, position, prior=False, key2=False, gates=0, enabled=True):
    # The three initialized drive words immediately precede the sequencer table.
    r.cpu.mem_write(0x4588, bytes(r.cpu.mem_read(0xfeeaa720+0x588, 12)) if enabled else bytes(12))
    calls, messages = stage_calls(r, prior, gates)
    saved = r.cpu.context_save()
    prepare(r, index)
    r.cpu.context_restore(saved)
    calls.insert(0, (LOG, (0, 5, None, None, 1), 0))
    split = calls.index((0x10ea, (16,), ENVELOPES+64))+position if position < 2 else len(calls)
    until(r, AGAIN, PAUSE[position], *calls[:split])
    v.require((depth(r, PROP), depth(r, FILE)) == (4, position), "registration boundary")
    saved = r.cpu.context_save()
    pick(r, (PROP,), PROP)
    defaults = registrations(r, messages, key2)
    park(r, PROP, bulk.IDLE)
    r.cpu.context_restore(saved)
    if position < 2:
        until(r, PAUSE[position]+1, 0xfe0fceee, *calls[split:])
    v.require([r.load(FM+0xc8+108*i) for i in range(3)] == [int(enabled), int(enabled), 0],
              "drive enable table")
    deliveries = messages[4:]
    deliveries[position:position] = defaults
    v.require(len(deliveries) == depth(r, FILE) == 23+key2
              and r.load(FM+64) == 0x80 and not r.load(FILE_STATE+28), "initial file queue")
    return deliveries


def services(r, args, present=False):
    _, kind, key, ptr = args
    if kind == 0:
        return [LOG3, (0xfe4662b6, (5,), 1), (LOG, (0x24, 6), 0), (0xfe3f4aea, (), 0)]
    if kind == 2:
        steps = [LOG3, (0xfe46e86a, (0x24, 28, DRIVE), 0), (0xfe5ae610, (FM+0x88,), 0)]
        if not r.load(FM+0xc8):
            return [*steps, (LOG, (0x24, 5), 0), *MATCH]
        if present:
            steps.append((0xfe46e8d8, (1, 0, 0), 0))
        else:
            steps.extend([LOG3, (SET, (0x80000020, None, 4), 0)])
        steps.extend([LOG3, (SET, (0x80000021, None, 4), 0)])
        if not present:
            steps.extend([(LOG, (0x24, 5), 0), *MATCH])
        return steps
    v.require(kind == 1, "expected file property")
    level = 2 if 0x2010006 <= key <= 0x201000b or 0x2010010 <= key <= 0x2010012 else 3
    steps = [TAKE, (LOG, (0x24, level), 0)]
    if key == 0x205001d:
        steps.append(LOG3)
    if key == KEY and not r.load(FILE_STATE+28):
        steps.extend(MATCH)
    if key == 0x2040001 and r.load(FILE_STATE+28):
        steps.extend([(LOG, (0x24, 5), 0), (0xfe3f4aea, (1, 0), 0),
                      (SET, (KEY, FM+0x6c, 4), 0)])
    return [*steps, GIVE]


def drain(r, deliveries, position, present=False):
    r.code.extend(FILE_CODE)
    visits = []

    def record(cpu, address, size, data):
        visits.append((cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(REGS[0]), r.load(SEQ+32)))

    hook = r.cpu.hook_add(UC_HOOK_CODE, record, begin=COMPLETE-1, end=COMPLETE-1)
    before = r.load(SEQ+32)
    pick(r, (FILE,), FILE)
    pc = enter(r, FILE)
    for ptr, args in deliveries:
        receive(r, FILE, pc, ptr, args)
        result = body(r, services(r, args, present))
        v.require(result == FILE_STATE and r.load(FM+8) == result, "file action return")
        if args[1:3] == (1, KEY):
            v.require(r.load(FM+0x6c) == r.load(COUNT) and
                      r.load(FM+64) == (0x2000 if position == 2 else 0), "count callback slot")
        pc = NEXT
    r.cpu.hook_del(hook)
    park(r, FILE, bulk.IDLE)
    expected = []
    if position != 2:
        expected.append((0xfe31d1c7, 0x80, before))
        before ^= 0x80
    if not present:
        expected.append((0xfe31eac9, 0x2000, before))
        before ^= 0x2000
    v.require(visits == expected and r.load(SEQ+32) == before and r.load(FM+60) == COMPLETE
              and r.load(FM+64) == 0x2000 and r.load(FILE_STATE+28) == (1 if present else 2),
              "callback sites, masks and file state")
    return before


def trial(r, index, position, prior, key2, enabled=True):
    inbox = start(r)
    deliveries = post(r, index, position, prior, key2, enabled=enabled)
    mask = drain(r, deliveries, position)
    v.require(mask == (0 if prior else 0x100000) | (0x80 if position == 2 else 0)
              and r.load(inbox+16) >> 16 == int(not mask), "index two post")
    return mask


def exercise(r):
    transport(r, 2, True, "delayed")


def sweep(rom):
    for position in range(3):
        mask = trial(Replay(rom), 15, position, False, False, False)
        print("PASS: disabled drives", position, hex(mask))
    for index in (0, 7, 15):
        for position in range(3):
            for prior in (False, True):
                for key2 in (False, True):
                    mask = trial(Replay(rom), index, position, prior, key2)
                    print("PASS: file order", index, position, prior, key2, hex(mask))


if __name__ == "__main__":
    run("v880", exercise, [], "64 delayed property turns after the file worker blocks")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
