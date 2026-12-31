# SPDX-License-Identifier: GPL-2.0-or-later
"""V351–360. Dispatch the exact setup envelope through the mode 3 worker."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STACK
from test_startup_clear import CODE
from test_startup_usb_controller_bus import (DMA, EVENT, LINE, POLL, PORT, READY, SCAN,
                                            UC_ARM_REG_SP, supply)
from test_startup_usb_controller_poll import (BLOCK, BUS, CURRENT, DONE, GET, HEAD, HELD,
                                             LIMIT, LOG, MANAGER, POST, PRIVATE, SET, SPACE,
                                             STAGES, TAKE, WORKER, advance, idle_call, pending,
                                             service, until)
from test_usb_replay import bundle, run, v, verify_v33

CHANNEL = 0xc8040000
SECOND, DATA = LINE+24, EVENT+2
REGISTER, TIME, DIV = 0xfe3dd88e, 0xfe50f32e, 0xfe3f44f0
PICK, CALL, CLEAR = 0xfe3df7c7, 0xfe3dfae0, 0xfe3f43c8
RX, TX = 0xfe3de2a8, 0xfe3de8ca
PREP = [(0xfe3df748, 0xfe3df964), (0xfe3dfa7c, 0xfe3dfcfe),
        (0xfe3de8ca, 0xfe3de9c0), (0xfe3debb8, 0xfe3dee64), (RX, 0xfe3de440)]


def entry(r, stage):
    frames = pending(r, stage)
    for page in (CHANNEL, PORT, 0xd2090000, 0xd4010000):
        if not any(a <= page <= b for a, b, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    r.store(0xd209066c, 1)
    r.store(0x46b4, 39)
    for ptr, size in ((DMA, 512), (LINE, 48), (CHANNEL, 512), (PORT, 256)):
        r.cpu.mem_write(ptr, bytes(size))
    for item in (LINE, SECOND):
        r.store(item+12, 1)
    v.require(r.load(0xfeeaa720+BUS-0x4000+0xa8) == 1000, "controller initial value")
    for offset, value in ((4, EVENT), (8, DATA), (16, 0), (20, 0), (28, 52),
                          (56, 0), (60, 0), (0xa8, 1000), (0xc0, 1000)):
        r.store(BUS+offset, value)
    r.store(DMA+8, 21)
    r.store(DMA+48, DMA)
    r.cpu.mem_write(DMA+60, bytes([128, 1]))
    r.store(CURRENT+4, 1)
    idle_call(r, READY, 0, DMA, 0, 0)
    r.store(CURRENT+4, 0)
    service(r, 20, DMA, LIMIT)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-16384)
    r.code.extend([*CODE, *PREP])
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in
              (LOG, SPACE, SET, CLEAR, POLL, GET, POST, REGISTER, TIME, DIV,
               0xfe3f4440, 0xfe3f4448, 0xfe3f3e0c))]
    return frames


def pick(r, stage):
    frames = entry(r, stage)
    until(r, PICK, CALL, (SPACE, (52, None), supply(r, 0)),
          (SPACE, (54, None), supply(r, 1)), (SET, (51, 1), 0),
          (SPACE, (55, None), supply(r, 0)), (CLEAR, (51, 2), 0),
          (0xfe3f43d0, (51, 63, 0), 0), (0xfe52a4cc, (135,), 0),
          *((POLL, (51, mask, None), int(mask != 1)) for mask in (8, 16, 32, 4, 1)),
          (GET, (54, None), supply(r, BLOCK)))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (STAGES[stage][2], 1024, 1, 3)
              and r.load(PRIVATE) == WORKER and r.load(DONE) == MANAGER
              and r.load(HELD) and r.load(CURRENT) == DMA, "mode 3 dispatch")
    return frames


def note(level):
    return LOG, (0, level), 0


def prefix(rx):
    commands = [(0xfe74be1c, 2, 0), (0xfe74be08, 1, 3 if rx else 0),
                (0xfe74be08, 2, 511), (0xfe74be08, 3, 1),
                (0xfe74be08, 0, 0x101 if rx else 0x111),
                (0xfe74bdb8, 1, 511), (0xfe74bdb8, 2, 1), (0xfe74bdb8, 0, 1 if rx else 3)]
    calls = [(REGISTER, args, 0) for args in commands]
    # The plain register fixture leaves the channel stop bit set at each poll.
    if rx:
        return [note(1), note(22), note(1), *calls]
    return [note(2), *calls, (TIME, (), 100), note(2), note(22), note(1)]


RATE = [(TIME, (), 200), (DIV, (1024000, 0, 100, 0), 10240), note(2)]
PAIR = [(0xfe3f4440, (), 7), (0xfe3f4448, (7,), 0)]
STOP = [note(3), *PAIR, (0xfe3f3e0c, (0, 3), 0)]
RESTART = [note(22), *STOP, *PAIR, *PAIR, (0xfe3ddd88, (), 0), *PAIR,
           (REGISTER, (0xfe74bda4, 11, 0), 17), note(22), (0xfe3f3e0c, (0, 22), 0)]
POLL_READY = (REGISTER, (0xfe74bdf4, 0, 0), 0)


def recycling(failed):
    return [*([note(6)] if failed else []), (0xfe3ddc00, (), 0), (POST, (56, BLOCK), 0),
            (CLEAR, (51, 1), 0), (POLL, (51, 4, None), 1), (0xfe52a552, (135,), 0)]


def released(r, buf, failed):
    ptr = r.load(BLOCK+24)
    v.require(r.load(ptr) == int(failed) and r.load(BLOCK+4) == buf+1024
              and not r.load(BLOCK+12) and not r.load(PRIVATE) and not r.load(PRIVATE+8)
              and r.load(CURRENT) == DMA and r.load(DONE) == MANAGER
              and r.load(HEAD) == MANAGER+40 and r.load(HELD) == 1,
              "callback woke driver and returned the single block")


def transfer(r, stage, fault):
    pick(r, stage)
    rx = stage == "receive"
    v.require(not rx or fault not in ("controller", "line"), "no extra take for receive")
    r.code.remove((TAKE, TAKE+4))
    r.store(BUS+20, int(fault == "channel"))
    r.store(BUS+16, int(fault == "line"))
    calls = [*prefix(rx), (TAKE, (DATA, 1000 if rx else 1002), 9 if fault == "dma" else 0)]
    if fault in ("dma", "channel"):
        calls.extend([note(22), note(22)])
        if not rx:
            calls.extend([*STOP, *RATE])
    elif rx:
        calls.append(note(22))
    else:
        calls.extend([*RATE, (TAKE, (EVENT, 1000), 9 if fault == "controller" else 0)])
        calls.append(note(6) if fault else POLL_READY)
    if fault:
        calls.extend(RESTART)
    advance(r, CALL+1, SCAN, [*calls, *recycling(bool(fault))])
    released(r, STAGES[stage][2], bool(fault))
    v.require(not r.load(BUS+20) and not r.load(BUS+16)
              and r.load(CHANNEL+4) == (0 if fault else 1024), "failure word and channel")


def exercise(r):
    transfer(r, "header", None)


def matrix(rom):
    for stage in STAGES:
        for fault in (None, "dma", "channel", "controller", "line"):
            if stage == "receive" and fault in ("controller", "line"):
                continue
            transfer(Replay(rom), stage, fault)
            print("PASS: mode 3", stage, fault, "callback", int(bool(fault)))


if __name__ == "__main__":
    run("v360", exercise, [], "64 setup envelopes through worker dispatch, callback and pool return")
    matrix(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
