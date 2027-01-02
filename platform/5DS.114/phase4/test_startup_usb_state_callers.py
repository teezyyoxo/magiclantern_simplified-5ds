# SPDX-License-Identifier: GPL-2.0-or-later
"""V1251–1260. Check direct state setter callers and both initializer references."""
from pathlib import Path
import re
import struct
import sys

from unicorn import UC_HOOK_CODE

from test_services import Replay
from test_startup_usb_callback_setup import (ALT, CALLBACK, DEFAULTS, DRIVER, OWNER, Q,
                                             REGISTER, TAIL, exercise, register, slots)
from test_startup_usb_first_state import PROFILES, sample, start, wake, worker
from test_usb_replay import bundle, run, v, verify_v33

CREATE, SET, ROW = 0xfe5729c2, 0xfe310e30, 0xfe9f836c
SITES = {SET: (0xfe572a12,), 0xfe3241ac: (0xfe310e36,), 0xfe49d86c: (0xfe310e46,),
         CREATE: (0xfe0f5a18,), REGISTER: (0xfe0f0bc8,),
         0xfe49ddf0: (0xfe49d966, 0xfe49dc8c), 0xfe324212: (0xfe32450a, 0xfe3245b0)}


def callers(rom, target):
    # Check direct Thumb transfers to one USB setup routine in the primary mapping.
    # Check wide branch target alignment before decoding the upper bits.
    hits = set()
    for match in re.finditer(rb'(?=.[\xf0-\xf7].[\x80-\xbf\xd0-\xdf\xf0-\xff])', rom, re.S):
        i = match.start()
        if i & 1:
            continue
        x, y = struct.unpack_from("<HH", rom, i)
        pc = 0xfe000000+i+4
        low = (y & 2047)*2
        if (pc+low-target) & 4095:
            continue
        sign, j1, j2 = (x >> 10) & 1, (y >> 13) & 1, (y >> 11) & 1
        if y & 0x1000:
            dest = (pc+low+((x & 1023) << 12)+((1 ^ sign ^ j1) << 23)
                    +((1 ^ sign ^ j2) << 22)-(sign << 24))
        elif ((x >> 6) & 15) < 14:
            dest = pc+low+((x & 63) << 12)+(j1 << 18)+(j2 << 19)-(sign << 20)
        else:
            continue
        if dest == target:
            hits.add(pc-4)
    for address in range(target-2050, target+2046, 2):
        word = struct.unpack_from("<H", rom, address-0xfe000000)[0]
        if word >> 11 == 28:
            delta = ((word+1024) % 2048-1024)*2
        elif 0xd000 <= word < 0xde00:
            delta = ((word+128) % 256-128)*2
        elif word & 0xf500 == 0xb100:
            delta = ((word & 0x200) >> 3)+((word & 0xf8) >> 2)
        else:
            continue
        if address+4+delta == target:
            hits.add(address)
    return tuple(sorted(hits))


def pointers(rom, target):
    return tuple(0xfe000000+m.start() for ptr in (target+1, target+1-0x2000000)
                 for m in re.finditer(re.escape(struct.pack("<I", ptr)), rom) if not m.start() % 4)


def references(rom):
    for target, expected in SITES.items():
        v.require(callers(rom, target) == expected, "direct state path")
        v.require(pointers(rom, target) == ((ROW+4,) if target == CREATE else ()),
                  "aligned Thumb reference")
    v.require([m.start() for m in re.finditer(re.escape(struct.pack("<I", ROW)), rom)]
              == [0x571e94], "responder table reference")


def trace(r):
    sites = []
    for pc in (REGISTER, CREATE, SET, 0xfe3241ac, 0xfe49d86c):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: sites.append(pc), begin=pc, end=pc)
    return sites


def cold(r, accepted):
    sites = trace(r)
    register(r, accepted)
    v.require(sites == [REGISTER, CREATE, SET, 0xfe3241ac, 0xfe49d86c],
              "first registration sequence")
    return len(sites)


def trial(r, cut, profile, indirect):
    _, manager = start(r, cut)
    sample(r, PROFILES[profile])
    context = r.cpu.context_save()
    sites = trace(r)
    active = int(profile in ("two", "last"))
    before = bytes(r.cpu.mem_read(OWNER, 20))
    v.require(r.load(OWNER) == 1 and r.load(DRIVER) == active and r.load(ROW+4) == CREATE+1,
              "registered owner")
    if indirect:
        Replay.call(r, r.load(ROW+4), (), 1)
    else:
        Replay.call(r, REGISTER+1, (66, 25, 4), 0, *TAIL[:2])
    v.require(sites == ([CREATE] if indirect else [REGISTER, CREATE])
              and r.cpu.mem_read(OWNER, 20) == before and r.load(Q) == worker.CLIENT
              and r.load(Q+16) == 16 and r.load(DRIVER+96) == r.load(ALT+48) == CALLBACK
              and slots(r) == DEFAULTS, "repeat stops before both setters")
    r.cpu.context_restore(context)
    wake(r, manager)
    return active


if __name__ == "__main__":
    run("v1260", exercise, [], "64 cold registration comparisons before caller checks")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    references(rom)
    for flag in (True, False):
        print("PASS: cold", flag, cold(Replay(rom), flag))
    for cut in range(4):
        for profile in ("off", "one", "two", "last"):
            for indirect in (False, True):
                print("PASS: caller", cut, profile, indirect, trial(Replay(rom), cut, profile, indirect))
