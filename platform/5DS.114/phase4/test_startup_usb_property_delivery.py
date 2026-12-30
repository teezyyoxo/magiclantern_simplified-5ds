# SPDX-License-Identifier: GPL-2.0-or-later
"""V72. Follow the two channel producers through acknowledgment and dispatch."""
from itertools import product

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay
from test_startup_usb_channels import CHANNEL
from test_startup_usb_record_owners import (ALLOC, BASE, FREE, LOG, METHODS, allocate, bind,
                                            clear, delivery, setup, v)
from test_startup_usb_recovery_checks import (INPUT, OBJECT, PACKET, PAYLOAD, ROOT, SHORT,
                                              STORE_SHORT, STORE_WIDE, WIDE)
from test_usb_replay import run

MANAGER, STATE, CLIENT = BASE+1800, 0x9bf0, BASE+2000
PRODUCERS = {5: WIDE, 6: SHORT}
RECEIVERS = {5: 0xfe25ce85, 6: 0xfe25d363}
STORE = {5: STORE_WIDE, 6: STORE_SHORT}
TASK = 0xfe417f09
BRIDGE = 0xfe3f4420
REGIONS = [(BRIDGE, BRIDGE+4), (STORE_SHORT, 0xfe4185ec), (0xfe4181b0, 0xfe41822e), (0xfe417f9c, 0xfe417fa2),
           (0xfe4661f4, 0xfe466226), (0xfe465a94, 0xfe465ab8), (TASK-1, 0xfe417f8a),
           (0xfe25ce84, 0xfe25cf20), (0xfe25d1fa, 0xfe25d224), (0xfe25d310, 0xfe25d322),
           (0xfe25d362, 0xfe25d3c6)]


def submit(r, path, value, handle, match, fallback):
    def copy(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    payload, packet = PAYLOAD+32*path, PACKET+32*path
    r.store(INPUT, value)
    active = CHANNEL if match else CHANNEL-1
    r.store(MANAGER+28, active)
    calls = [(0xfe41847c, (0, 4), payload), (0xfe3f44f8, (payload, 4), clear(r)),
             (0xfe3f4528, (payload, INPUT, 4), copy), (ALLOC, (24,), packet),
             (0xfe3f4488, (43,), 0), (LOG, (66, 1, None, 0, 0), 0),
             (0xfe4644fe, (42, OBJECT, path, packet, 24), int(fallback))]
    if fallback:
        calls.extend([(LOG, (66, 6, None, 1, path), 0),
                      (0xfe464474, (42, OBJECT, path, packet, 24), 0)])
    if match:
        calls.append((0xfe3f4418, (44, MANAGER, 5, handle, CHANNEL), 0))
    Replay.call(r, PRODUCERS[path] | 1, (CHANNEL, 0, INPUT, 4), 0x80000000 if match else active,
                *calls)
    r.store(INPUT, value ^ 1)
    v.require([r.load(packet+i) for i in range(0, 16, 4)] == [0, CHANNEL, payload, 4]
              and r.load(payload) == value, "copied payload survives input change")
    return packet, payload


def dispatch(r, path, packet, payload, value, busy):
    calls = [(0xfe3f44e0, (45, 0), 0), (0xfe3f4488, (43,), 0),
             (LOG, (66, 1, None, 0, path), 0)]
    # Model a successful synchronous service by tail-calling the indexed
    # method with the object and envelope. Preserve the caller's return PC.
    target = r.load(METHODS+path*8+4)
    v.require(target == RECEIVERS[path], "dispatch table")
    r.store(STATE+16, busy)
    if path == 5:
        effects = [(LOG, (66, 3, None, value), 0), (0xfe2d8548, (16,), 0),
                   (0xfe2d81dc, (16,), 0)]
        if not value and not busy:
            effects.append((0xfe417482, (0, 0, 0), 0))
    else:
        effects = [(LOG, (66, 3, None, CHANNEL, value), 0), *delivery(r, 3, 16, value)]
    effects.append((0xfe41a3d8, (0, payload), 0))
    before = r.load(OBJECT+112)

    def bridge(cpu, pc, size, data):
        args = tuple(cpu.reg_read(reg) for reg in REGS)
        sp = cpu.reg_read(UC_ARM_REG_SP)
        v.require(args == (43, OBJECT, path, packet) and sp % 8 == 0 and r.load(sp) == 24,
                  "task dispatch arguments")
        cpu.reg_write(REGS[0], OBJECT)
        cpu.reg_write(REGS[1], packet)
        cpu.reg_write(UC_ARM_REG_PC, target)

    hook = r.cpu.hook_add(UC_HOOK_CODE, bridge, begin=BRIDGE, end=BRIDGE)
    try:
        Replay.call(r, TASK, (OBJECT, path, packet, 24), 0, *calls, *effects,
                    (FREE, (packet,), 0), (0xfe3f4124, (45,), 0))
    finally:
        r.cpu.hook_del(hook)
    v.require(r.load(OBJECT+112) == (value if path == 5 else before), "saved channel state")


def exercise(r):
    setup(r, (0x4000, 0x5000, OBJECT))
    r.code.extend(REGIONS)
    for i in range(4):
        allocate(r, i)
    bind(r, 3, 16, {16: 3})
    r.store(ROOT, OBJECT)
    r.store(OBJECT+4, 42)
    r.store(OBJECT+8, 43)
    r.store(OBJECT+44, 45)
    r.store(0x511c, MANAGER)
    r.store(MANAGER+4, 44)
    r.store(STATE+36, CLIENT)
    r.store(CLIENT+28, 0xfe417483)
    orders = ((5, 6), (6, 5))
    for stores, order, value, busy, match, fallback in product(
            orders, orders, (0, 1), (0, 16), (False, True), (False, True)):
        for path in stores:
            handle = 52+path
            Replay.call(r, STORE[path] | 1, (handle,), handle)
        r.store(OBJECT+112, 9)
        items = [(path, *submit(r, path, value, handle, match, fallback)) for path in order]
        for path, packet, payload in items:
            dispatch(r, path, packet, payload, value, busy)
        v.require(r.load(OBJECT+112) == value and r.load(OBJECT+40) == handle, "final state")


if __name__ == "__main__":
    run("v72", exercise, [], "8192 packet routes, 4096 acknowledgments and 4096 fallback posts")
