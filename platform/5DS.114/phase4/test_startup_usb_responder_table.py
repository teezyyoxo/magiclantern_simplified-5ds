# SPDX-License-Identifier: GPL-2.0-or-later
"""V1301–1310. Register the responder names and dispatch through the firmware registry."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE

import test_startup_usb_owner_lifetime as owner
from test_services import REGS, Replay
from test_startup_usb_callback_setup import (BUFFER, CLIENT, HANDLE, LOG, OWNER, PACKET, Q,
                                             packet, task)
from test_startup_usb_client_gate import copy
from test_startup_usb_state_callers import CREATE, ROW, callers, exercise, pointers
from test_usb_replay import bundle, run, v, verify_v33

ADD, DISPATCH, MAP = 0xfe571a90, 0xfe4658ae, 0x110000
LOCK = (0xfe3f44e0, (88,), 0)
UNLOCK = (0xfe3f4480, (88,), 0)
ALLOC = 0xfe3f4510


def registry(r, repeat):
    r.code.extend([(ADD, ADD+24), (0xfe4657c8, 0xfe465810), (0xfe465834, 0xfe46587e),
                   (DISPATCH, 0xfe46590e), (0xfe304c04, 0xfe304c76), (0xfe304d2e, 0xfe304df0),
                   (0xfe304e7c, 0xfe304ef8), (0xfe305126, 0xfe30514a),
                   (0xfe46ebaa, 0xfe46ebde), (0xfe48b700, 0xfe48b714)])
    v.require(not r.load(0x5398) and not r.load(ROW+24), "empty registry and terminator")
    Replay.call(r, 0xfe4657d9, (), None, (ALLOC, (1048,), MAP),
                (0xfe3f4248, (None, 1), 88), (0xfe3f44d0, (None, 1), 90), limit=2000)
    v.require(r.load(0x5398) == MAP and r.load(MAP+12) == 256, "registry initialized")
    names = [r.load(ROW+i) for i in (0, 8, 16)]
    for name in names[:2]:
        Replay.call(r, DISPATCH+1, (name,), 0xffffffff, LOCK, UNLOCK)
    for epoch in range(1+int(repeat)):
        steps = [(0xfe3f44e8, (None, ROW, 32), copy(r))]
        for i, length in enumerate((33, 32, 15)):
            record = MAP+2048+i*64
            steps.extend([LOCK, UNLOCK])
            if epoch:
                steps.append((0xfe3f4520, (record,), 0))
            steps.extend([(ALLOC, (8,), record+epoch*16), LOCK])
            if not epoch:
                steps.append((ALLOC, (length+9,), MAP+3072+i*64))
            steps.append(UNLOCK)
        Replay.call(r, ADD+1, (), None, *steps, limit=10000)
        v.require(r.load(MAP+4) == 3, "unique entries")
        for i in range(3):
            ptr = r.load(MAP+3076+i*64)
            v.require(ptr == MAP+2048+i*64+epoch*16 and not r.load(ptr)
                      and r.load(ptr+4) == r.load(ROW+4+8*i), "resolved entry")
    return names


def trial(r, selector, value, repeat):
    original = owner.until
    visits = []
    for pc in (ADD, CREATE, owner.END):
        r.cpu.hook_add(UC_HOOK_CODE, lambda cpu, pc, *_: visits.append(pc), begin=pc, end=pc)

    def dispatch(machine, entry, stop, *calls):
        v.require(entry == owner.END+1 and stop == owner.WAIT, "exit request")
        saved = r.cpu.context_save()
        v.require(visits == [CREATE], "startup reached only the initializer")
        names = registry(r, repeat)
        Replay.call(r, DISPATCH+1, (names[0],), 1, LOCK, UNLOCK)
        v.require(r.load(OWNER) == 1 and r.load(Q+16) == 0x20010, "repeat blocked")
        r.cpu.context_restore(saved)
        r.cpu.reg_write(REGS[0], names[1])
        original(machine, DISPATCH+1, stop, LOCK, UNLOCK, *calls)

    with patch.object(owner, "until", dispatch):
        caller = owner.begin(r, selector, value)
    owner.drain(r)
    owner.retire(r, caller, 0)
    owner.queue(r, Q, 16, BUFFER)
    steps = [(0xfe2e49c8, (), 0), (0xfe326098, (36, 10), 82),
             (0xfe3f4470, (None, 16), HANDLE), (0xfe3f4368, (None, 0), 83), *task(CLIENT+1, 43)]
    for i, state in enumerate((0, value-1)):
        steps.extend([(LOG, (50, 1, None, state), 0), *packet(r, PACKET+64*i, 3-state)])
    Replay.call(r, DISPATCH+1, (r.load(ROW),), 0, LOCK, UNLOCK, *steps, limit=5000)
    v.require(visits == [CREATE]+[ADD]*(1+int(repeat))+[CREATE, owner.END, owner.END, CREATE]
              and r.load(OWNER) == 1 and r.load(OWNER+8) == 86 and r.load(Q+16) == 0x20010
              and r.load(PACKET) == 3 and r.load(PACKET+64) == 4-value, "named restart")
    return r.load(PACKET+64)


if __name__ == "__main__":
    run("v1310", exercise, [], "64 cold registration controls before named dispatch")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    v.require(not callers(rom, ADD) and not pointers(rom, ADD), "registration references")
    for selector in (0, 1, 2):
        for value in (1, 2):
            for repeat in (False, True):
                print("PASS: named", selector, value, repeat, trial(Replay(rom), selector, value, repeat))
