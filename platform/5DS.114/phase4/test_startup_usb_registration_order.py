# SPDX-License-Identifier: GPL-2.0-or-later
"""V1181–1190. Schedule the cold client on either side of the state callbacks."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

import test_startup_usb_client_switch as cold
import test_startup_usb_priority_change as manager
import test_startup_usb_source_driver as source
from test_services import REGS, Replay, STACK, STOP
from test_startup_stage_fifth_recovery import queue
from test_startup_usb_callback_setup import (ALT, CALLBACK, DEFAULTS, DRIVER, HANDLE, OWNER,
                                             PACKET, POST, Q, TABLE, TASK, queues, slots, task)
from test_startup_usb_client_gate import CLIENT as ENTRY, DECODE, LOOP, RECORD, TRACE
from test_startup_usb_handoff_decode import until
from test_startup_usb_priority_block import BLOCK, BUFFER, SWITCH
from test_startup_usb_priority_close import release
from test_startup_usb_priority_ties import CLIENT, CURRENT, MANAGER, RUN, append, order
from test_startup_usb_resume_sources import CALLBACKS
from test_startup_usb_source_return import setup_call
from test_usb_replay import bundle, run, v, verify_v33

CALLER = RUN+2560
CUTS = (0xfe572a0a, 0xfe572a0e, 0xfe310e3a, 0xfe572a16)


def take(r, pc, i, *calls):
    address = PACKET+64*i
    until(r, pc, DECODE, *calls, *release(r, address))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 3
              and r.load(address) == 0xa5a5a5a5, "close delivered once")
    until(r, DECODE+1, LOOP)


def asleep(r, cut, top):
    contexts = []
    count = max(0, cut-1)

    def split(machine, entry, end, calls):
        v.require(machine is r and entry == cold.INIT+1, "cold caller")
        code = r.code.copy()
        queues(r)
        r.code.extend(code)
        r.store(0x5c74, 4096)
        r.cpu.mem_write(CALLER, bytes(512))
        r.store(CURRENT, CALLER)
        steps = []
        for pc, args, ret in calls:
            if pc == 0xfe3f4360:
                steps.extend(task(args[3], 33 if args[3] == TASK else 42))
            elif pc != POST:
                steps.append((pc, args, HANDLE if pc == 0xfe3f4470 and args[1] == 16 else ret))
        # The final two services follow the callback pair. Each callback
        # consumes five services, including allocation and the packet copy.
        mark = len(steps)-2-(2-count)*5
        until(r, entry, CUTS[cut], *steps[:mark])
        v.require(r.load(OWNER+8) == (84 if cut else 0) and r.load(OWNER+4) == HANDLE
                  and (r.load(ALT+48) == CALLBACK) == (count >= 1)
                  and (r.load(DRIVER+96) == CALLBACK) == (count == 2)
                  and r.load(Q+16) == 16+(count<<16), "registration cut")
        caller = r.cpu.context_save()
        # Supply the initial time slice. Later selections follow the kernel.
        append(r, CLIENT)
        append(r, CALLER)
        r.store(CURRENT, CLIENT)
        r.cpu.reg_write(UC_ARM_REG_SP, top)
        until(r, ENTRY+1, LOOP)
        for i in range(count):
            take(r, LOOP+1, i, TRACE)
        until(r, LOOP+1, SWITCH, TRACE)
        order(r, CALLER)
        v.require(r.load(Q) == CLIENT and r.load(CURRENT) == CALLER, "early client parked")
        contexts.append(r.cpu.context_save())
        r.cpu.context_restore(caller)
        until(r, CUTS[cut]+1, end, *steps[mark:])
        direct = int(count < 2)
        order(r, CALLER, *([CLIENT] if direct else []))
        v.require(r.load(CURRENT) == CALLER and r.load(Q+16) == 16+((2-count-direct)<<16)
                  and r.load(Q) == (0 if direct else CLIENT) and not r.load(TABLE)
                  and r.load(OWNER+8) == 84 and slots(r) == DEFAULTS, "caller retained")
        if count == 0:
            v.require(r.load(BUFFER) == PACKET+64, "second close queued")

    # The older registration helper requires both packets still allocated.
    # The client can release the first packet before the second post here.
    with patch.object(source, "registration", cold.cold), patch.object(cold, "segment", split):
        setup_call(r)
    v.require(len(contexts) == 1, "one startup sequence")
    append(r, MANAGER)
    r.store(0x46bc, 4)  # Leave the third queue free for the peer.
    queue(r, Q+88, 4, BUFFER+512)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    for reg, arg in zip(REGS, (HANDLE+4, BUFFER+640, 0)):
        r.cpu.reg_write(reg, arg)
    until(r, BLOCK, SWITCH)
    v.require(r.load(Q+88) == CALLER, "caller parked")
    r.cpu.context_restore(contexts[0])
    if count < 2:
        v.require(r.load(CURRENT) == CLIENT, "direct delivery selected")
        take(r, r.cpu.reg_read(UC_ARM_REG_LR), count)
        if not count:
            take(r, LOOP+1, 1, TRACE)
        until(r, LOOP+1, SWITCH, TRACE)
    order(r, MANAGER)
    v.require(r.load(CURRENT) == MANAGER and r.load(Q) == CLIENT and r.load(Q+16) == 16
              and not r.load(RECORD+32) and slots(r) == DEFAULTS, "two closes drained")
    return r.cpu.context_save()


def trial(r, cut):
    with patch.object(manager, "asleep", lambda machine: asleep(machine, cut, STACK-8192)):
        client = manager.setup(r)
    manager.deliver(r)
    v.require(slots(r) == DEFAULTS and not r.load(TABLE), "open delivered before selection")
    manager.finish(r)
    manager.block(r)
    manager.decode(r, client)
    v.require(slots(r) == DEFAULTS and r.load(TABLE) == 2, "selected before construction")
    manager.enable(r)
    v.require(slots(r) == CALLBACKS and r.load(RECORD+32) == manager.FRESH, "both installed")
    return max(0, cut-1), int(cut < 3), int(cut < 2)


if __name__ == "__main__":
    run("v1190", manager.exercise, [], "64 manager publication and client enable comparisons")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for cut in range(4):
        print("PASS: order", cut, *trial(Replay(rom), cut), "both installed")
