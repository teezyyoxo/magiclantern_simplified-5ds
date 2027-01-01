# SPDX-License-Identifier: GPL-2.0-or-later
"""V941–950. Test both index-four clients with the USB manager still suspended."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R9, UC_ARM_REG_SP

from test_services import STACK

from test_startup_stage_drive_ready import mount, worker
from test_startup_stage_fourth_consumer import (ALLOC, COMPLETE, CONSUMER, CURRENT, END, LOG,
                                                MATCH, Replay, SEQ, SWITCH, arrival, bulk, drain,
                                                fourth, initial, preserve_file, stage_three, stage_two,
                                                transport, until, words)
from test_startup_stage_natural_order import USB, Services, page
from test_startup_stage_service_fifo import queue
from test_startup_stage_service_recovery import (BUILDER, LINE_ID, PROP, RESUME, RESUME_CODE, STAGES,
                                                 check_usb, control, order, overlap, stalled)
from test_usb_replay import bundle, run, v, verify_v33

GUI, RING, PAYLOAD, STORAGE = 0x4b80, 0x1c7f0, 0x355000, 0x356000
HANDLE, CLIENT = 0x20020, 0x2d3fc


def clients(r, original):
    # Keep the two producers native. Bound device operations, allocation,
    # task creation and the downstream consumers of the request records.
    for p in (0x93a0, CLIENT, RING, PAYLOAD, STORAGE):
        page(r, p)
    r.code.extend([(0xfe60b0d0, 0xfe60b1fa), (0xfe12b23c, 0xfe12b30c),
                   (0xfe12b188, 0xfe12b1f0), (0xfe3f4498, 0xfe3f449c)])
    r.store(0x46bc, 16)
    queue(r, r.load(0x5d50)+15*44, 1024, STORAGE)
    for p in (GUI+12, GUI+40, 0x946c, 0x93a4):
        r.store(p, 0)
    calls = []
    for pc, args, result in original:
        if pc == 0xfe60b13c:
            calls.extend([(0xfe46512c, (None, 3), 0), (0xfe5e2506, (25,), result),
                          (0xfe5e1756, (), 0), (0xfe5e25de, (), 0),
                          (0xfe5e81ee, (14, 25, 0), 0), (0xfe6160f8, (), 0),
                          (0xfe5e8de8, (25,), 0), (0xfe5e26a8, (0, CLIENT, 24), 0)])
            calls.extend((p, (14, 0x93e4), 0) for p in
                         (0xfe5eeed6, 0xfe5d25fa, 0xfe5ef4ce, 0xfe5ef8fe, 0xfe5efd86))
            calls.append((0xfe5e2d6e, (), 0))
        elif pc == 0xfe12b23c:
            calls.extend([(LOG, (0x85, 3), 0), (0xfe3f4460, (None, 1024), HANDLE),
                          (0xfe3f4478, (None, 23, 8192, 0xfe12b1f1, 0), 0x202),
                          (ALLOC, (12,), PAYLOAD)])
        else:
            calls.append((pc, args, result))
    return calls


def gui(r):
    # Keep the event receive, type-five dispatch, payload copy and callback.
    # The intervening GUI initialization is a supplied success boundary.
    r.code.extend([(0xfe12b20a, 0xfe12b23a), (0xfe12b8f4, 0xfe12b8fa),
                   (0xfe13f5c6, 0xfe13f5f0), (0xfe13f968, 0xfe13f97a)])
    r.cpu.reg_write(UC_ARM_REG_R4, GUI)
    r.cpu.reg_write(UC_ARM_REG_R5, 0xfe743808)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-57344)
    until(r, 0xfe12b20b, 0xfe13f5f0, (LOG, (131, 3), 0),
          (0xfe3f4528, (None, PAYLOAD, 12), Services(r).copy), (0xfe3f4520, (PAYLOAD,), 0))
    sp = r.cpu.reg_read(UC_ARM_REG_SP)
    v.require(r.cpu.mem_read(sp+64, 12) == words(COMPLETE, 0x8000, 24) and not r.load(GUI+12),
              "GUI callback copied before release")
    r.cpu.reg_write(UC_ARM_REG_R9, 0x7384)
    until(r, 0xfe13f969, 0xfe13f97a, *MATCH)


def trial(r, stage="header", profile="pending"):
    inbox, signals = overlap(r, stage, profile)
    events = []
    for p in (BUILDER, RESUME, 0xfe49d5b0, 0xfe0f11dc, 0xfe60b13c, 0xfe12b23c):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: events.append(pc), begin=p, end=p)
    position = int(profile in ("ack", "drive", "both"))
    prior = profile in ("prior", "ack")
    value = {"pending": None, "sentinel": 255}.get(profile, 0)
    frame, deliveries = initial(r, position, value if prior else None)
    saved = r.cpu.context_save()
    if profile in ("drive", "error"):
        listener, q = mount(r, deliveries, position)
        file_frame = worker(r, listener, q, profile == "error")
    else:
        drain(r, deliveries, position)
        file_frame = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "clients ready")
    stage_three(r, inbox, file_frame, True)
    fourth(r, frame, profile == "report", value, prior, clients)
    q = r.load(0x5d50)+15*44
    v.require(r.cpu.mem_read(CLIENT, 24) == words(COMPLETE, 0x94bc, 4, 14, 25, 0x1000)
              and r.load(0x93a0) == 1 and r.load(GUI+48) == HANDLE and r.load(GUI+12) == 1
              and r.load(q+16) == 0x10400 and r.load(STORAGE) == RING
              and r.cpu.mem_read(RING, 16) == words(5, 0, PAYLOAD, 0)
              and r.cpu.mem_read(PAYLOAD, 12) == words(COMPLETE, 0x8000, 24),
              "client record and queued GUI initialization")
    expected = [0xfe49d5b0, 0xfe0f11dc, 0xfe60b13c, 0xfe12b23c]
    expected_signals = [("controller", PROP)]
    if profile == "ack":
        expected_signals.append(("completion", LINE_ID))
    mask = 0x209000 if value in (None, 255) else 0x9000
    replies = {"gui": (0x8000,), "client": (0x1000,), "both": (0x1000, 0x8000),
               "reverse": (0x8000, 0x1000), "sentinel": (0x8000, 0x1000)}
    for bit in replies.get(profile, ()):
        saved = r.cpu.context_save()
        if bit == 0x8000:
            gui(r)
        else:
            # Supply a completion using the actual stored client and bit.
            Replay.call(r, r.load(CLIENT), (r.load(CLIENT+20),), None, *MATCH)
        r.cpu.context_restore(saved)
        mask ^= bit
        v.require(r.load(SEQ+32) == mask and r.load(inbox+16) >> 16 == int(not mask),
                  "one completion at a time")
    if mask:
        until(r, END+1, SWITCH)
        v.require(r.load(CURRENT) == bulk.IDLE and r.load(inbox) == CONSUMER, "consumer parked")
    else:
        until(r, END+1, 0xfe0fce98)
        v.require(r.load(CURRENT) == CONSUMER and r.load(r.cpu.reg_read(UC_ARM_REG_SP)+4) == 5
                  and r.load(inbox+16) == 10, "next index received")
    check_usb(r)
    if profile != "ack":
        stalled(r, 0)
    v.require(events == expected and signals == expected_signals and r.load(USB+24) == 0x20002
              and r.load(bulk.QUEUE) == bulk.WORKER, "no independent USB wake")
    if mask:
        control(r, False)
    else:
        r.code.extend(RESUME_CODE)
        Replay.call(r, RESUME, (2,), 0)
        order(r, CONSUMER, bulk.MANAGER)
        v.require(r.load(CURRENT) == CONSUMER and not bulk.suspended(r, bulk.MANAGER),
                  "explicit resume behind consumer")
    v.require(events == expected+[RESUME], "explicit resume only")
    return mask


def exercise(r):
    transport(r, 1, False, "delayed")


def sweep(rom):
    for stage in STAGES:
        for profile in ("pending", "prior", "sentinel", "drive", "error", "report", "ack",
                        "gui", "client", "both", "reverse"):
            mask = trial(Replay(rom), stage, profile)
            print("PASS: index4", stage, profile, hex(mask), "explicit only")


if __name__ == "__main__":
    run("v950", exercise, [], "64 delayed property controls with resource result one")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
