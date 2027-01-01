# SPDX-License-Identifier: GPL-2.0-or-later
"""V931–940. Enter index four, register its property and exercise the callback."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_startup_services import COPY, STAGE
from test_startup_stage_consumer import CONSUMER
from test_startup_stage_file_completion import COMPLETE, MATCH, NEXT, body, receive
from test_startup_stage_natural_order import (CALL, CURRENT, END, PM_BOX, SWITCH, Services,
                                              preserve_file, stage_three, stage_two, words)
from test_startup_stage_property_delivery import ALLOC, FREE, MACHINE, PM
from test_startup_stage_provider_choice import (AGAIN, ENVELOPES, FILE, LOG, PAUSE, PROP, REGS,
                                                Replay, SEQ, arrival, bulk, depth, drain, park,
                                                pick, prepare, registrations, select, stage_calls,
                                                start, transport, until)
from test_usb_replay import bundle, run, v, verify_v33

KEY, RECORD, TOKEN, DATA = 0x80030003, 0x33fd00, 0x33fd40, 0x33fd80
PACKET, ENV, OWNER = 0x33fc00, 0x33fc40, 0x33fc80
REGISTER, HANDLER = 0xfe0f11af, 0xfe0f11b5


def owner(r, value, linked):
    # The external declaration is supplied while the property task is active.
    r.code.extend([(0xfe3518f0, 0xfe35190e), (0xfe34f856, 0xfe34faa2)])
    r.cpu.mem_write(DATA, words(KEY, 0, 0, 0, 0, 0, 4, value))
    saved = r.cpu.context_save()
    Replay.call(r, STAGE, (PM_BOX, PM, 0, DATA, 32), 0, (0x10ea, (16,), ENV+16))
    r.cpu.context_restore(saved)
    receive(r, PROP, NEXT, ENV+16, (PM, 0, DATA, 32))
    steps = [] if linked else [(ALLOC, (36,), RECORD)]
    steps.extend([(0xfe3f4528, (RECORD+4, DATA+28, 4), Services(r).copy),
                  (ALLOC, (24,), OWNER)])
    if linked and value != 255:
        steps.extend([(0x10ea, (16,), ENV+32), *MATCH])
    v.require(body(r, [*steps, (FREE, (DATA,), 0)]) == MACHINE and r.load(RECORD+24) == OWNER
              and r.load(RECORD+4) == value and r.load(RECORD+8) == 4, "supplied property owner")


def initial(r, position, prior=None):
    # Save the actual property receive frame before yielding to FileMgr.
    r.cpu.mem_write(0x4588, bytes(r.cpu.mem_read(0xfeeaa720+0x588, 12)))
    calls, messages = stage_calls(r)
    saved = r.cpu.context_save()
    prepare(r, 15)
    select(r, 15)
    r.cpu.context_restore(saved)
    split = calls.index((0x10ea, (16,), ENVELOPES+64))+position
    until(r, AGAIN, PAUSE[position], (LOG, (0, 5, None, None, 1), 0), *calls[:split])
    saved = r.cpu.context_save()
    pick(r, (PROP,), PROP)
    defaults = registrations(r, messages)
    if prior is not None:
        owner(r, prior, False)
    park(r, PROP, bulk.IDLE)
    frame = r.cpu.reg_read(UC_ARM_REG_LR)-1, r.cpu.reg_read(UC_ARM_REG_SP)
    until(r, SWITCH+1, 0xfe27d9e4)
    v.require(r.load(PROP+80) == frame[1]-64 and r.load(frame[1]-12) == frame[0]+1,
              "property receive frame")
    r.cpu.context_restore(saved)
    until(r, PAUSE[position]+1, END, *calls[split:])
    deliveries = messages[4:]
    deliveries[position:position] = defaults
    v.require(depth(r, FILE) == len(deliveries) == 23, "file order")
    return frame, deliveries


def fourth(r, frame, error=False, value=None, prior=False, clients=None):
    r.code.extend([(0xfe0f11ae, 0xfe0f1282), (0xfe4661c8, 0xfe466226), (0xfe35008a, 0xfe3500bc)])
    visits = []

    def callback(cpu, pc, size, data):
        visits.append(tuple(cpu.reg_read(reg) for reg in REGS))

    hook = r.cpu.hook_add(UC_HOOK_CODE, callback, begin=HANDLER-1, end=HANDLER-1)
    calls = [(LOG, (0, 5, None, None, 4), 0), (LOG, (139, 3), 0),
             (0xfe60b13c, (14, 25, COMPLETE, 0x1000), int(error))]
    if error:
        calls.append((LOG, (139, 6, None, 1), 0))
    calls.extend((pc, (), 0) for pc in (0xfe50ca8e, 0xfe5b9684, 0xfe417446, 0xfe5dfbbc))
    calls.extend([(0xfe464784, (139, 0x70800), 0x3200000),
                  (0xfe45e938, (0x3200000, 0x70800), 0), (0xfe2d1926, (), 0),
                  (0xfe2d1730, (0xfd7a0000,), 0), (0xfe594fbe, (18,), 0),
                  (0xfe12b23c, (COMPLETE, 0x8000, 131, 23, 24), 0),
                  (0xfe52aa06, (82, 25, 0, 0), 0), (0xfe5712b0, (), 0),
                  (ALLOC, (20,), PACKET), (COPY, (PACKET+16, None, 4), Services(r).copy),
                  (0x10ea, (16,), ENV)])
    if clients is not None:
        calls = clients(r, calls)
    code = r.code
    r.code = [(a, b) for a, b in code if not any(a <= pc < b for pc, _, _ in calls)]
    until(r, 0xfe0fce99, SWITCH, *calls)
    lr, sp = r.cpu.reg_read(UC_ARM_REG_LR), r.cpu.reg_read(UC_ARM_REG_SP)
    r.code = code
    v.require(r.load(CURRENT) == PROP and r.load(SEQ+32) == 0x209000
              and r.load(SEQ+28) == 5 and r.load(PM+4) == PM_BOX and not depth(r, PROP)
              and r.cpu.mem_read(ENV, 16) == words(PM, 3, PACKET, 20)
              and r.cpu.mem_read(PACKET, 20) == words(HANDLER, 0, REGISTER, 1, KEY),
              "direct handoff to property worker")
    until(r, SWITCH+1, frame[0])
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == frame[1], "restored property frame")
    until(r, frame[0]+1, CALL, (0x1284, (ENV,), 0))
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS) == (PM, 3, PACKET, 20), "registration")
    complete = value is not None and value != 255
    steps = [(ALLOC, (24,), TOKEN)]
    if not prior:
        steps.append((ALLOC, (36,), RECORD))
    elif complete:
        steps.extend([(0x10ea, (16,), ENV+32), *MATCH])
    steps.append((FREE, (PACKET,), 0))
    v.require(body(r, steps) == MACHINE and r.load(0x452c) == TOKEN and r.load(TOKEN) == 1
              and r.load(RECORD) == KEY and r.load(RECORD+28) == TOKEN+12, "new subscriber")
    if not prior and value is not None:
        owner(r, value, True)
    r.cpu.hook_del(hook)
    v.require(visits == ([(KEY, 0, RECORD+4, 4)] if value is not None else []),
              "property delivery count and origin")
    if complete:
        receive(r, PROP, NEXT, ENV+32, (PM, 4, TOKEN, 0))
        v.require(body(r, [(FREE, (TOKEN,), 0)]) == MACHINE and
                  r.load(RECORD+28) == r.load(RECORD+32) == RECORD+28, "unsubscribed")
    else:
        v.require(r.load(RECORD+28) == TOKEN+12, "still subscribed")
    park(r, PROP, CONSUMER)
    until(r, SWITCH+1, lr-1)
    v.require(r.cpu.reg_read(UC_ARM_REG_SP) == sp, "restored startup")
    until(r, lr, END)
    v.require(r.load(CURRENT) == CONSUMER and r.load(SEQ+32) == (0x9000 if complete else 0x209000),
              "index four handler returned")


def trial(r, position=0, error=False, value=1, prior=False):
    inbox = start(r)
    frame, deliveries = initial(r, position, value if prior else None)
    saved = r.cpu.context_save()
    drain(r, deliveries, position)
    file_frame = preserve_file(r)
    arrival(r)
    r.cpu.context_restore(saved)
    v.require(stage_two(r, inbox, "last") == 0, "second-stage clients")
    stage_three(r, inbox, file_frame)
    fourth(r, frame, error, value, prior)
    return r.load(SEQ+32)


def exercise(r):
    transport(r, 2, True, "prop")


def sweep(rom):
    for position in (0, 1):
        for error in (False, True):
            for value in (None, 0, 254, 255, 256):
                for prior in ((False,) if value is None else (False, True)):
                    mask = trial(Replay(rom), position, error, value, prior)
                    print("PASS: owner", position, error, value, prior, hex(mask))


if __name__ == "__main__":
    run("v940", exercise, [], "64 property-first queue checks after the second resource result")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
