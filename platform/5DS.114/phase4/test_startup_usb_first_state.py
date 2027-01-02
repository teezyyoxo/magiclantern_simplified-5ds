# SPDX-License-Identifier: GPL-2.0-or-later
"""V1201–1210. Separate the first provider store from the first open."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

import test_startup_usb_gate_wait as gate
import test_startup_usb_gate_wake as worker
from test_services import REGS, Replay, STACK
from test_startup_usb_callback_setup import ALT, CALLBACK, DEFAULTS, DRIVER, TABLE, slots
from test_startup_usb_client_switch import BOOT
from test_startup_usb_gate_ready import RESULT, park, resume
from test_startup_usb_handoff_decode import until
from test_startup_usb_manager_return import CLIENT_TOP
from test_startup_usb_priority_post import DEST
from test_startup_usb_registration_order import asleep
from test_startup_usb_status import ACCESS, services
from test_usb_replay import bundle, run, v, verify_v33

LOG = 0xfe3f4530
PREPARE = [(0xfe49cdc4, (), 0), (0xfe311b20, (), 0), (0xfe49cc24, (), 0),
           (0xfe311b44, (), 0), (worker.SLEEP, (20,), 0)]
PROFILES = {"off": (), "retained": (), "one": (1,), "two": (2,), "retry": (3, 2),
            "last": (0x10002, 0, 3, 2), "fallback": (0, 3, 0, 1)}


def watch(r, events):
    def record(cpu, access, addr, size, value, data):
        events.append((cpu.reg_read(UC_ARM_REG_PC), addr, value))

    def callback(cpu, pc, *_):
        events.append((pc, r.load(TABLE), cpu.reg_read(REGS[1])))

    for address in (DRIVER, ALT, DRIVER+28):
        r.cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=address, end=address+3)
    r.cpu.hook_add(UC_HOOK_CODE, callback, begin=CALLBACK-1, end=CALLBACK-1)


def start(r, cut):
    r.cpu.mem_map(CLIENT_TOP-4096, 4096)
    with patch.object(gate, "asleep", lambda machine: asleep(machine, cut, CLIENT_TOP)):
        client, manager = worker.queue(r)
    v.require(not r.load(ALT) and not r.load(DRIVER) and r.load(DRIVER+28) == r.load(BOOT+DRIVER+28-0x4000) == 2
              and slots(r) == DEFAULTS and not r.load(TABLE), "initial provider state")
    r.code.extend([(0xfe49d34a, 0xfe49d5b0), (0xfe49cdfa, 0xfe49cebc),
                   (worker.GIVE, worker.GIVE+10)])
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (worker.SLEEP, ACCESS))]
    r.store(DRIVER+48, worker.RING)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    until(r, 0xfe49d34b, 0xfe49ce12, (worker.FREE, (worker.OUT,), 0), *PREPARE)
    return client, manager


def sample(r, words):
    r.store(worker.PIN, (1 << 16) if words else 0)
    until(r, 0xfe49ce13, worker.SEND, *list(services(words))[1:])
    v.require(r.load(worker.DONE) == worker.MANAGER and r.load(worker.Q) == worker.CLIENT
              and not r.load(TABLE) and not r.load(ALT), "both wait before signal")


def wake(r, manager):
    worker.signal(r)
    saved = park(r)
    resume(r, manager)
    v.require(r.load(worker.Q) == worker.CLIENT and not r.load(TABLE)
              and not r.load(worker.DONE+8), "manager returned before client notification")
    return saved


def trial(r, cut, profile):
    _, manager = start(r, cut)
    if profile == "retained":
        r.store(DRIVER+28, 1)  # Compare a different prior result on the disabled line.
    initial = r.load(DRIVER+28)
    events = []
    watch(r, events)
    words = PROFILES[profile]
    sample(r, words)
    status = words[-1] if words else initial
    active = int(bool(words) and status == 2)
    writes = [(0xfe49c8be if active else 0xfe49c8c6, DRIVER, active),
              (0xfe49c8c0 if active else 0xfe49c8c8, DRIVER+28, status)] if words else []
    v.require(events == writes and r.load(DRIVER) == active and r.load(DRIVER+28) == status,
              "worker state writes")
    wake(r, manager)
    v.require(events == writes, "no callback on give")
    if status == 1:
        until(r, RESULT+1, 0xfe49d93c)
        v.require(r.cpu.reg_read(REGS[0]) == 27 and events == writes, "stop request first")
        return active, status, "27"
    batch = gate.open_post(r)
    until(r, RESULT+1, gate.BEFORE, *batch[:4], batch[-1])
    gate.order(r, gate.MANAGER, gate.CLIENT)
    v.require(r.load(gate.LOCK+8) == 1 and not r.load(TABLE), "worker already unlocked")
    gate.finish(r)
    v.require(events == writes+[(0xfe49d964, DRIVER, 1), (CALLBACK-1, 0, 1)]
              and r.load(DEST) == 2 and slots(r) == DEFAULTS, "manager notifies once")
    return active, status, "open"


if __name__ == "__main__":
    run("v1210", worker.exercise, [], "64 native setup completion comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for cut in range(4):
        for profile in PROFILES:
            print("PASS: first", cut, profile, *trial(Replay(rom), cut, profile))
