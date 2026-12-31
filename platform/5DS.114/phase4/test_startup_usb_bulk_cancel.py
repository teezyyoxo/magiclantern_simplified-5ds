# SPDX-License-Identifier: GPL-2.0-or-later
"""V371–380. Distinguish idle timer cancellation from queued bulk cancellation."""
from pathlib import Path
import sys

from test_clock import make_ring
from test_services import REGS, Replay, STACK, STOP
from test_startup_usb_bulk_worker import (BLOCK, BUS, CALL, CLEAR, CURRENT, DMA, DONE, GET, HEAD,
                                          HELD, MANAGER, PAIR, PICK, POLL, POST, PRIVATE,
                                          SCAN, SET, SPACE, STAGES, UC_ARM_REG_SP, WORKER,
                                          advance, entry, note, supply, until)
from test_startup_usb_bulk_waits import (CTRL_TAKE, DMA_IRQ, HANDLE, MAIL, POLL_READY,
                                         RATE, RING, RX_TAKE, TX_TAKE, UC_ARM_REG_LR, prefix, wait)
from test_usb_replay import bundle, run, v, verify_v33

TIMER, NODE = 0x5c90, 0x110400
FREE, ACTIVE = TIMER+44, TIMER+60
HANDLE_WORD, COUNT = BUS+124, BUS+128
RELEASE, ACQUIRE, TICK = 0xfe3ddc01, 0xfe3ddc39, 0xfe46d9cb
CALLBACK = 0xfe3ddbe3
TAIL = (0xfe3f3daa, (7,), 0)
JOB, POOL = HANDLE+4, HANDLE+6
NONE = 0xffffffff


def call(r, entry, args, *calls):
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-20480)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, value in zip(REGS, args):
        r.cpu.reg_write(reg, value)
    until(r, entry, STOP, *calls)
    return r.cpu.reg_read(REGS[0])


def fixture(r, stage):
    frames = entry(r, stage)
    r.code.extend([(0xfe3ddbe2, 0xfe3ddc84), (0xfe46d806, 0xfe46d946),
                   (0xfe46d97e, 0xfe46da40), (0xfe324faa, 0xfe325014),
                   (POST, POST+4), (GET, GET+4), (DMA_IRQ-1, 0xfe3dfe78),
                   (0xfe3dffe8, 0xfe3e0000), (0xfe3dfda4, 0xfe3dfdd6)])
    r.store(0x46bc, 5)
    for obj, ring in ((MAIL, RING), (MAIL+44, RING+32)):
        r.cpu.mem_write(obj, bytes(44))
        r.store(obj+16, 8)
        r.store(obj+20, ring)
        r.store(obj+36, 0x10000)
    r.store(BUS+36, JOB)
    r.store(BUS+44, POOL)
    r.store(BUS+96, 0)
    r.store(BUS+100, 0)
    r.cpu.mem_write(TIMER, bytes(0x94))
    r.store(TIMER+4, 37)
    make_ring(r, FREE, NODE, NODE+64)
    make_ring(r, ACTIVE)
    r.store(COUNT, 1)
    r.store(BUS+136, 0)
    r.store(HANDLE_WORD, NONE)
    return frames


def arm(r):
    call(r, RELEASE, (), *PAIR, *PAIR, *PAIR)
    v.require(not r.load(COUNT) and r.load(HANDLE_WORD) == 74
              and r.load(ACTIVE+4) == NODE and r.load(NODE+20) == 4010
              and r.load(NODE+24) == CALLBACK, "idle timer owner")


def tick(r, ms, fire=False):
    callback = [PAIR[1], note(1), (SET, (51, 8), 0), PAIR[0]] if fire else []
    call(r, TICK, (ms*1000000,), PAIR[0], *callback, TAIL)


def cancel(r, profile):
    if profile == "held":
        call(r, ACQUIRE, (), PAIR[0], TAIL)
        v.require(r.load(COUNT) == 2 and r.load(HANDLE_WORD) == NONE, "nested activity")
        return
    arm(r)
    tick(r, 4009)
    v.require(r.load(ACTIVE+4) == NODE and r.load(TIMER+8) == 4009, "still pending")
    calls = [*PAIR]
    if profile == "expired":
        tick(r, 1, True)
        v.require(r.load(HANDLE_WORD) == NONE and r.load(ACTIVE+4) == ACTIVE, "fired")
    elif profile == "stale":
        # Model an earlier external removal, leaving the activity owner's handle intact.
        v.require(call(r, 0xfe46d97f, (74,), *PAIR) == 0, "prior timer removal")
        calls.extend([*PAIR, (0xfe3f3e0c, (0, 38, None, 21), 0)])
    else:
        calls.extend(PAIR)
    call(r, ACQUIRE, (), *calls)
    v.require(r.load(COUNT) == 1 and r.load(HANDLE_WORD) == NONE
              and r.load(ACTIVE+4) == ACTIVE and r.load(TIMER+32) == 0, "idle timer removed")
    tick(r, 1)


def dispatch(r, stage, profile):
    frames = fixture(r, stage)
    cancel(r, profile)
    v.require(not call(r, POST, (JOB, BLOCK)) and r.load(RING) == BLOCK
              and r.load(MAIL+16) == 0x10008 and r.load(MAIL+60) == 8, "real queued descriptor")
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
    idle = profile == "expired"
    polls = [(POLL, (51, 8, None), int(not idle))]
    if idle:
        polls.extend([(POLL, (51, 55, None), 0), note(22)])
    until(r, PICK, CALL, (SPACE, (52, None), supply(r, 0)),
          (SPACE, (JOB, None), supply(r, 1)), (SET, (51, 1), 0),
          (SPACE, (55, None), supply(r, 0)), (CLEAR, (51, 2), 0),
          (0xfe3f43d0, (51, 63, 0), 0), (0xfe52a4cc, (135,), 0), *polls,
          *((POLL, (51, mask, None), int(mask != 1)) for mask in (16, 32, 4, 1)))
    v.require(r.load(MAIL+16) == 8 and r.load(HELD) and r.load(PRIVATE) == WORKER
              and r.load(DONE) == MANAGER and r.load(CURRENT) == DMA
              and tuple(r.cpu.reg_read(reg) for reg in REGS) == (STAGES[stage][2], 1024, 1, 3),
              "descriptor survived idle decision")
    return frames


def returned(r, stage, profile):
    dispatch(r, stage, profile)
    rx = stage == "receive"
    site = RX_TAKE if rx else TX_TAKE
    until(r, CALL+1, site, *prefix(rx))
    now = wait(r, site, 20, "ready")
    if not rx:
        until(r, site+5, CTRL_TAKE, *RATE)
        wait(r, CTRL_TAKE, now, "ready")
        site = CTRL_TAKE
    closing = [PAIR[0], TAIL] if profile == "held" else [*PAIR, *PAIR, *PAIR]
    advance(r, site+5, SCAN, [note(22) if rx else POLL_READY, *closing,
                              (CLEAR, (51, 1), 0), (POLL, (51, 4, None), 1),
                              (0xfe52a552, (135,), 0)])
    v.require(r.load(MAIL+16) == 8 and r.load(MAIL+60) == 0x10008 and r.load(RING+32) == BLOCK
              and not r.load(PRIVATE) and r.load(HEAD) == MANAGER+40,
              "return to free pool")
    if profile == "held":
        v.require(r.load(COUNT) == 1 and r.load(HANDLE_WORD) == NONE
                  and r.load(ACTIVE+4) == ACTIVE, "one owner remains")
    else:
        v.require(not r.load(COUNT) and r.load(HANDLE_WORD) == 76
                  and r.load(ACTIVE+4) != ACTIVE, "fresh idle deadline")


def exercise(r):
    returned(r, "header", "pending")

def sweep(rom):
    for stage in STAGES:
        for profile in ("pending", "expired", "stale", "held"):
            returned(Replay(rom), stage, profile)
            print("PASS: idle timer", profile, stage, "descriptor returned")


if __name__ == "__main__":
    run("v380", exercise, [], "64 idle cancellations with native bulk queue and descriptor return")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
