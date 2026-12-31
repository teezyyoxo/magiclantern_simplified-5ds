# SPDX-License-Identifier: GPL-2.0-or-later
"""V521–530. Compare queued GUI delivery with the timer at the second power stage."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R5

from test_services import STACK
from test_startup_usb_abort_review import (POWER_TASK, SWITCH, UC_ARM_REG_SP, final_stage, unchanged)
from test_startup_usb_power_inline import (CURRENT, GUI, GUI_LOG, IGNORED, LABEL, LOG, MASK, MEDIA,
                                           PARAM, QUEUE, RING, STATE, STAGES, TAKEN,
                                           Replay, begin, call, interrupt, pending, trigger, until, words)
from test_usb_replay import bundle, run, v, verify_v33

EVENTS, CONTROL = QUEUE+44, QUEUE+88
GUI_HANDLE, CTRL_HANDLE = 0x2000e, 0x20010
CTRL, MSG, OBJ, RECEIVE = 0xa3bc, 0x30ae0, 0x115500, 0x115600
PROP, GET = 0x1000014f, 0xfe3f4498
SEM, POOL, WAKE = 0x126, 0x128, 0x12a
ORDERS = ("gui", "timer", "early", "missing", "undrained", "stale")


def page(r, address):
    if not any(lo <= address <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(address & ~4095, 4096)


def queues(r):
    for a in (RING, 0xda74, 0x5b884, MSG):
        page(r, a)
    r.code.extend([(0xfe12b188, 0xfe12b1f0), (0xfe12b20a, 0xfe12b23c),
                   (0xfe12b89a, 0xfe12b8ec), (0xfe2fe6da, 0xfe2fe860),
                   (0xfe513238, 0xfe513260), (0xfe513354, 0xfe51342a), (0xfe513122, 0xfe513128)])
    r.store(0x46bc, 8)
    for q, capacity, storage in ((EVENTS, 1024, 0x116000), (CONTROL, 512, 0x117000)):
        r.cpu.mem_write(q, bytes(44))
        r.store(q+16, capacity)
        r.store(q+20, storage)
        r.store(q+24, (capacity-1)*0x10001)
        r.store(q+36, 0x10000)
    for ptr in (GUI+12, GUI+40):
        r.store(ptr, 0)
    r.store(GUI+36, r.load(GUI))
    r.store(GUI+48, GUI_HANDLE)
    for offset, value in ((8, SEM), (16, POOL), (20, CTRL_HANDLE), (32, WAKE)):
        r.store(CTRL+offset, value)


def enqueue(r, frame, alarm, order):
    begin(r, frame, alarm, order in ("early", "missing", "undrained"), True)
    queues(r)
    until(r, 0xfe0f31a1, 0xfe0f31a4, GUI_LOG)
    v.require(words(r, RING) == (3, 32, PARAM, 0) and words(r, PARAM, 3) == (MEDIA, 0x8000, 1)
              and words(r, EVENTS+16, 3) == (0x10400, 0x116000, 1023 << 16)
              and r.load(0x116ffc) == RING and r.load(GUI+12) == 1
              and words(r, STATE, 2) == (1, 0x8000), "GUI event queued without reply")
    if order == "stale":
        interrupt(r, 128)
    until(r, 0xfe0f31a5, SWITCH)
    v.require(r.load(QUEUE) == POWER_TASK and r.load(MASK) == 0x8000,
              "waiting for queued callback")
    unchanged(r)
    return r.cpu.context_save()


def forward(r):
    # The queue receives and sends run in the replay. Supply task turns,
    # controller record allocation, semaphore and wake flag services.
    def allocate(pool, dest):
        r.store(dest, MSG)
        return 0

    def depth(q, dest):
        r.store(dest, r.load(CONTROL+16) >> 16)
        return 0

    services = (0xfe3f42e0, 0xfe3f42e8, 0xfe3f44a8, 0xfe3f44e0, 0xfe3f4480)
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in services)]
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-57344)
    r.cpu.reg_write(UC_ARM_REG_R4, GUI)
    r.cpu.reg_write(UC_ARM_REG_R5, 0xfe743808)
    until(r, 0xfe12b20b, 0xfe12b23a, (LOG, (132, 1), 0),
          (0xfe2bd754, (1,), 0), (0xfe3f44e0, (SEM, 0), 0),
          (0xfe3f42e0, (POOL, None), allocate), (0xfe3f42e8, (CTRL_HANDLE, None), depth),
          (0xfe3f44a8, (WAKE, 1), 0), (0xfe3f4480, (SEM,), 0), (0xfe2bd754, (0,), 0))
    v.require(not r.load(GUI+12) and r.load(EVENTS+16) == 1024 and not r.load(EVENTS+24)
              and r.load(CONTROL+16) == 0x10200 and r.load(0x1177fc) == MSG
              and words(r, MSG, 3) == (PROP, 0, PARAM), "controller handoff")
    v.require(call(r, GET, (CTRL_HANDLE, RECEIVE, 0)) == 0 and r.load(RECEIVE) == MSG
              and not r.load(CONTROL+24) and r.load(CONTROL+16) == 512, "controller dequeue")


def route(r, present=True, active=True):
    r.code.extend([(0xfe61b1a2, 0xfe61b1d8), (0xfe61b29c, 0xfe61b29e), (0xfe61b2bc, 0xfe61b306),
                   (0xfe61aef0, 0xfe61af20), (0xfe61b458, 0xfe61b480),
                   (0xfe6dd796, 0xfe6dd808), (0xfe6ddc0c, 0xfe6ddc1c),
                   (0xfe6ddd16, 0xfe6ddd18), (0xfe6ddf78, 0xfe6ddf80),
                   (0xfe6de078, 0xfe6de07a), (0xfe6de0ba, 0xfe6de0c4),
                   (0xfe6e2c86, 0xfe6e2cb0), (0xfe6e327c, 0xfe6e3286),
                   (0xfe48688c, 0xfe486960), (0xfe4882b4, 0xfe4882c4), (0xfe487f6e, 0xfe487f70)])
    r.store(0xda74, OBJ if present else 0)
    steps = []
    if present:
        for ptr, value in ((0xda6c, 0x120), (0xd2a0, OBJ), (0xd2b4, 23), (OBJ, 0xfe6dd797)):
            r.store(ptr, value)
        steps = [(0xfe3f4328, (0x120, 0), 0), (LOG, (131, 3), 0), (0xfe462600, (), 0),
                 (0xfe6dd45c, (), 0), LABEL, TAKEN if active else IGNORED, (0xfe3f4330, (0x120,), 0)]
    # Defer the priority 17 worker until the controlled dispatcher returns.
    r.store(CURRENT+4, 1)
    v.require(call(r, 0xfe61b1a3, words(r, r.load(RECEIVE), 3), *steps) == 0, "controller return")
    r.store(CURRENT+4, 0)
    unchanged(r)


def trial(r, stage, order):
    _, frame, alarm = pending(r, stage)
    frame = enqueue(r, frame, alarm, order)
    if order == "timer":
        trigger(r, True, 0x8000)
    if order != "undrained":
        forward(r)
        route(r, order != "missing", order != "timer")
    if order == "gui":
        trigger(r, True, 0x8000, False)
    if order in ("missing", "undrained"):
        v.require(words(r, STATE, 2) == (1, 0x8000) and r.load(QUEUE)
                  and r.load(GUI+12) == int(order == "undrained"), "second stage still waiting")
    else:
        v.require(words(r, STATE, 2) == (1, 0) and not r.load(QUEUE)
                  and r.load(QUEUE+16) == 10, "one completion delivered directly")
        final_stage(r, frame, 15413, alarm)


def exercise(r):
    trial(r, "header", "gui")


def sweep(rom):
    for stage in STAGES:
        for order in ORDERS:
            r = Replay(rom)
            trial(r, stage, order)
            print("PASS: queued", stage, order, "GUI depth", r.load(GUI+12), "stage", r.load(STATE))


if __name__ == "__main__":
    run("v530", exercise, [], "64 queued GUI callbacks before timer expiry with USB suspended")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
