# SPDX-License-Identifier: GPL-2.0-or-later
"""V1161–1170. Observe both immediate notifications on a native client ring."""
from pathlib import Path
import sys
from itertools import product

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE

from test_services import REGS, Replay
from test_startup_usb_callback_image import ALT, CALLBACK, DEFAULTS, DRIVER, OWNER, TABLE, boot, slots
from test_startup_usb_client_queue import CLIENT, PACKET, START as REGISTER, START_CODE, posted
from test_startup_usb_client_switch import exercise
from test_startup_usb_line_selection import EVENT, INIT, LINE, LOG, SEEN, START
from test_startup_usb_priority_block import BUFFER, HANDLE, POST, Q, queues
from test_startup_usb_priority_ties import MANAGER, append
from test_usb_replay import bundle, run, v, verify_v33

END, TASK, SETUP = 0xfe0f0c60, 0xfe49d34b, 0xfe49d5b0
TAIL = [(0xfe40d88e, (), 0), (0xfe11b08c, (), 0), (0xfe418644, (66, 25, 4), 0),
        (0xfe416e5c, (66, 25, 4), 0), (0xfe5dee48, (67, 25, None, 1, 4), 0),
        (0xfe0fc88e, (157, 25), 0), (0xfe5dff96, (0xfe41491f, 3), 0),
        (0xfe41763a, (0xfe41491f, 4), 0), (0xfe0f5ee4, (), 0), (EVENT, (0, 0x4000), 0)]


def task(entry, index):
    return [(0x1c98, (entry, 0, 0, 4096, 25), index), (0x1c90, (index,), 0)]


def packet(r, addr, code):
    calls = posted(r, addr, code)
    return [*calls[:3], calls[-1]]


def prepare(r):
    boot(r, 0xa5)
    queues(r)
    append(r, MANAGER)
    r.cpu.mem_map(0x385000, 4096)
    r.store(0x5c74, 4096)
    r.code.extend([*START_CODE, (INIT, END), (START, LINE), (0xfe323e6c, 0xfe323edc),
                   (SETUP, 0xfe49d67a), (POST, POST+4)])


def calls(r, accepted, states):
    steps = [(LOG, (139, 5), 0), (0xfe4c3f74, (0,), 0), (0xfe4c3fc4, (), 0),
             (0xfe4dd8f0, (r.load(0xfea01000), 25), int(not accepted))]
    if accepted:
        steps.extend([(0xfe3f43f8, (None, 1), 60), (0xfe3f43f8, (None, 1), 62),
                      (0xfe49670c, (), 64), *task(TASK, 33), (0xfe3f43f8, (None, 1), 70),
                      (0xfe3f43f8, (None, 0), 72), (0xfe3f4470, (None, 10), HANDLE-2),
                      (0xfe49b58c, (), 42), (0xfe3f4508, (1024,), 0),
                      (0xfe415994, (DRIVER+32, DRIVER+36), 0), (0xfe0f1570, (), 0),
                      (0xfe3f4528, (), 0)])
    else:
        steps.extend([(LOG, (49, 6), 0), (0xfe4c40c6, (1,), 0)])
    steps.extend([(0xfe4c4086, (), 0), (0xfe2e49c8, (), 0), (0xfe326098, (36, 10), 82),
                  (0xfe3f4470, (None, 16), HANDLE), (0xfe3f4368, (None, 0), 83), *task(CLIENT+1, 42)])
    for i, value in enumerate(states):
        steps.extend([(LOG, (50, 1, None, value, 2 if value else 3), 0),
                      *packet(r, PACKET+64*i, 2 if value else 3)])
    return steps+TAIL


def observe(r):
    visits = []

    def watch(cpu, pc, *_):
        visits.append((pc, cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))

    def store(cpu, access, address, size, value, data):
        visits.append((address, size, value))

    for pc in (CALLBACK-1, POST):
        r.cpu.hook_add(UC_HOOK_CODE, watch, begin=pc, end=pc)
    for address in (ALT+48, DRIVER+96):
        r.cpu.hook_add(UC_HOOK_MEM_WRITE, store, begin=address, end=address+3)
    return visits


def register(r, accepted=True, states=(0, 0)):
    prepare(r)
    visits = observe(r)
    for address, value in zip((ALT, DRIVER), states):
        if value:
            r.store(address, value)
    Replay.call(r, INIT+1, (), None, *calls(r, accepted, states), limit=6000)
    expected = []
    for i, value in enumerate(states):
        dest = PACKET+64*i
        expected.extend([((ALT+48, DRIVER+96)[i], 4, CALLBACK), (CALLBACK-1, 0, value),
                         (POST, HANDLE, dest)])
        v.require(r.load(BUFFER+4*i) == dest and r.load(dest) == (2 if value else 3),
                  "ring order and message type")
    v.require(visits == expected and r.load(Q+16) == 0x20010, "registration and callback order")
    v.require(slots(r) == DEFAULTS and r.load(OWNER) == 1 and r.load(OWNER+4) == HANDLE
              and r.load(OWNER+8) == 84 and r.load(SEEN) == 1 and not r.load(TABLE)
              and r.load(DRIVER+12) == r.load(ALT+12) == int(accepted), "client registered")
    return visits


def trial(r, accepted, states):
    visits = register(r, accepted, states)
    original = tuple(visits)
    for address, value in zip((ALT, DRIVER), states):
        r.store(address, int(not value))
    # Exercise both outer and inner repeat guards after the inputs change.
    Replay.call(r, INIT+1, (), None, TAIL[-1])
    Replay.call(r, REGISTER+1, (66, 25, 4), 0, *TAIL[:2])
    v.require(tuple(visits) == original and r.load(Q+16) == 0x20010 and slots(r) == DEFAULTS
              and r.load(DRIVER+96) == r.load(ALT+48) == CALLBACK, "no repeated registration")
    return r.load(PACKET), r.load(PACKET+64)


if __name__ == "__main__":
    run("v1170", exercise, [], "64 cold queue comparisons before the repeat guards")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for accepted in (True, False):
        for states in product((0, 1, 2), repeat=2):
            messages = trial(Replay(rom), accepted, states)
            print("PASS: registration", accepted, *states, *messages)
