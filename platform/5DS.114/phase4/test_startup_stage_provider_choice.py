# SPDX-License-Identifier: GPL-2.0-or-later
"""V911–920. Carry the scanned property page through the FileMgr queue."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_SP

from test_services import STACK
from test_startup_selection import BASE, HEAD, PAGE, PROVIDER, SELECT, SELECTED
from test_startup_stage_file_completion import (AGAIN, COUNT, ENVELOPES, FILE, FILE_STATE, FM, KEY,
                                                LOG, PAUSE, PROP, REGS, Replay, SEQ, bulk, depth,
                                                drain, park, pick, prepare, registrations, stage_calls,
                                                start, transport, until)
from test_startup_stage_handoff import Services, words
from test_startup_stage_natural_order import arrival
from test_usb_replay import bundle, run, v, verify_v33


def select(r, index):
    # Discard the older harness's page and descriptor. Scan both blocks
    # before any posted default can read the provider list.
    cpu = r.cpu
    cpu.mem_write(PROVIDER, bytes(0x3000))
    cpu.mem_write(HEAD, words(HEAD, HEAD))
    r.store(0x5164, 0x196)
    cpu.mem_map(BASE, 0x40000, UC_PROT_READ)
    copy = Services(r).copy
    copy(BASE, BASE+0x2000000, 0x40000)
    chosen = SELECTED-(15-index)*8192
    v.require(r.load(SELECTED) == 0xffff and r.load(BASE) == 0xffffffff, "recorded markers")
    if index != 15:
        # Controls change two markers in the private replay mirror only.
        v.require(r.load(chosen) == 0, "inactive candidate")
        r.store(SELECTED, 0)
        r.store(chosen, 0xffff)
    scans = []

    def observe(cpu, pc, size, data):
        scans.append(tuple(cpu.reg_read(reg) for reg in REGS[1:3]))

    def transfer(handle, dst, src, size):
        copy(dst, src, size)
        return 0

    hook = cpu.hook_add(UC_HOOK_CODE, observe, begin=0xfe469868, end=0xfe469868)
    r.code.extend(SELECT)
    cpu.reg_write(UC_ARM_REG_SP, STACK-16)
    cpu.reg_write(UC_ARM_REG_R4, 0x451c)
    cpu.reg_write(UC_ARM_REG_R5, 8192)
    cpu.reg_write(UC_ARM_REG_R6, 0x20000)
    until(r, 0xfe0ef9ab, 0xfe0ef9d6, (0xfe3f4510, (60,), PROVIDER),
          (0xfe3f43f0, (8192,), PAGE), (0xfe3f44e8, (PROVIDER+52, None, 4), copy),
          (0xfe2d2202, (None, PAGE, chosen, 0x1264), transfer))
    cpu.hook_del(hook)
    v.require(scans == [(BASE, 0xffff), (chosen+8192, 0xffffffff)]
              and r.load(0x455c) == PROVIDER and r.load(HEAD+4) == PROVIDER+40
              and r.load(PROVIDER+16) == chosen and r.load(PROVIDER+20) == BASE
              and r.load(PROVIDER+24) == PAGE and r.load(PROVIDER+52) == 0x2000000
              and cpu.mem_read(PAGE+4, 0x1260) == cpu.mem_read(chosen+4, 0x1260)
              and r.load(COUNT-8) == KEY and r.load(COUNT) <= 9999, "scanned FileMgr source")


def post(r, index, position, key2=False):
    # The three initialized drive words immediately precede the sequencer table.
    r.cpu.mem_write(0x4588, bytes(r.cpu.mem_read(0xfeeaa720+0x588, 12)))
    calls, messages = stage_calls(r)
    saved = r.cpu.context_save()
    prepare(r, 15)
    select(r, index)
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
    v.require([r.load(FM+0xc8+108*i) for i in range(3)] == [1, 1, 0],
              "drive enable table")
    deliveries = messages[4:]
    deliveries[position:position] = defaults
    v.require(len(deliveries) == depth(r, FILE) == 23+key2
              and r.load(FM+64) == 0x80 and not r.load(FILE_STATE+28), "initial file queue")
    return deliveries


def trial(r, index=15, position=0, key2=False):
    inbox = start(r)
    deliveries = post(r, index, position, key2)
    v.require([a[3] for _, a in deliveries if a[1:3] == (1, KEY)] == [COUNT], "count origin")
    drain(r, deliveries, position)
    arrival(r)
    expected = 0x80 if position == 2 else 0
    v.require(r.load(SEQ+32) == expected and r.load(inbox+16) >> 16 == int(not expected)
              and r.load(FM+0x6c) == r.load(COUNT), "selected count and index two")
    return expected


def exercise(r):
    transport(r, 2, False, "file")


def sweep(rom):
    for index in (15, 0, 7):
        for position in range(3):
            for key2 in (False, True):
                mask = trial(Replay(rom), index, position, key2)
                print("PASS: selected", index, position, key2, hex(mask))


if __name__ == "__main__":
    run("v920", exercise, [], "64 queue priority controls with the file task added first")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
