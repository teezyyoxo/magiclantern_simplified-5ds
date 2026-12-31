# SPDX-License-Identifier: GPL-2.0-or-later
"""V301–310. Run setup with the real driver, both sleeps and the manager timer."""
from collections import deque
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC

from test_services import Replay
from test_startup_usb_access_budget import BUS, SET, WAKE, accesses
from test_startup_usb_gate_queue import (CLIENT, CURRENT, DONE, HEAD, LOCK, MANAGER, OUT, Q,
                                         QUEUE, RING, SWITCH, WORKER, order, queue)
from test_startup_usb_gate_release import IDLE, READY, idle_call
from test_startup_usb_gate_timer import PROGRAM, UC_ARM_REG_LR
from test_startup_usb_gate_wake import DRIVER, FREE, GIVE, SEND, STACK, UC_ARM_REG_SP
from test_startup_usb_natural_exit import enable, origin, stamp, until
from test_startup_usb_natural_stop import finish
from test_startup_usb_natural_wait import open_client, park, publish, resume, signal
from test_startup_usb_natural_wake import scan, wake
from test_startup_usb_natural_worker import service
from test_startup_usb_setup_budget import LEVEL, SLEEP, X
from test_startup_usb_setup_chain import ACCESS, BODY, HEADER, IN, NATIVE, OUT as BULK, plan
from test_startup_usb_setup_poll import POLL_CODE, TABLE
from test_usb_replay import bundle, run, v, verify_v33

DISPATCH = 0xfe49d34b


def begin(r):
    frames = queue(r)
    r.store(IDLE+8, 31)
    r.store(IDLE+48, IDLE)
    idle_call(r, READY, 0, IDLE, 0, 0)
    r.cpu.mem_write(WORKER+60, bytes([128, 1]))
    if not any(a <= X <= b for a, b, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(X, 4096)
    r.store(TABLE+20, LEVEL)
    r.store(LEVEL, 1 << 16)
    r.store(DRIVER+48, RING)
    # Synthetic buffers. The copy, conversion and bulk endpoints are services.
    r.store(DRIVER+32, 0)
    r.store(DRIVER+68, 49)
    r.store(DRIVER, 0)
    r.store(DRIVER+28, 7)
    r.code.extend([(0xfe49d34a, 0xfe49d5b0), (0xfe49cc24, 0xfe49cebc),
                   (GIVE, GIVE+10), HEADER, *BODY, *NATIVE, *POLL_CODE])
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    return frames


def advance(r, pc, end, calls):
    r.pending = deque(calls)
    r.cpu.ctl_remove_cache(end, end+8)
    r.cpu.emu_start(pc, end, count=300000)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == end and not r.pending, "setup continuation")


def sleep(r, pc, ms, calls):
    due = ms+20
    advance(r, pc, SWITCH, [*calls, origin(r, ms), (PROGRAM, stamp(due), 0)])
    order(r, IDLE, priority=31)
    v.require(r.load(CURRENT) == IDLE and r.load(HEAD) == WORKER+40
              and r.load(HEAD+4) == MANAGER+40 and r.load(MANAGER+52) == 15
              and r.load(DONE) == MANAGER and r.load(Q) == CLIENT
              and not r.load(LOCK+8) and r.load(QUEUE+16) == 10, "two active deadlines")
    worker = r.cpu.context_save()
    service(r, due-1, IDLE, due)
    service(r, due, WORKER, 15000)
    r.cpu.context_restore(worker)
    return r.cpu.reg_read(UC_ARM_REG_LR)


HELD = BUS+0xa4
COUNTS = {None: (293+1, 1, 335), "header": (293, 1, 326),
          "receive": (1, 0, 24), "payload": (2, 1, 41)}


def opened(r, stop=None, replies=(2,)):
    client, manager = begin(r)
    calls = plan(r, stop)
    v.require(tuple(sum(pc == op for pc, _, _ in calls) for op in (BULK, IN, ACCESS))
              == COUNTS[stop], "checked service totals")
    # Keep the hardware service replies explicit. Execute the actual pair around the transfers.
    r.store(HELD, 0)
    r.store(BUS+24, 51)
    r.code.extend([(0xfe311b20, 0xfe311b48), (0xfe3de18e, 0xfe3de1d8)])
    calls.remove((0xfe311b20, (), 0))
    i = calls.index((0xfe311b44, (), 0))
    calls[i:i+1] = [(WAKE, (), 0), (SET, (51, 16), 0), (0xfe3ddc00, (), 0)]
    v.require(len(calls) > 13 and all(pc == ACCESS for pc, *_ in calls[-13:-1])
              and calls[-1][0] == GIVE, "replace just the status sample")
    calls[-13:-1] = [(ACCESS, (op, reg-0x81, value), result) for word in replies
                     for op, reg, value, result in accesses(word, 1)]
    calls = [(pc, (49, *args[1:]) if pc == 0xfe3f4530 else args, value)
             for pc, args, value in calls]
    external = {pc for pc, _, _ in calls} - {SLEEP, GIVE}
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in external)]
    waits = [i for i, (pc, _, _) in enumerate(calls) if pc == SLEEP]
    v.require(len(waits) == 2 and waits[0] == 0, "setup plan")
    pc = sleep(r, DISPATCH, 0, [(FREE, (OUT,), 0)])
    advance(r, pc, 0xfe49ce08, calls[1:i])
    v.require(r.load(HELD) == 1 and r.load(DONE) == MANAGER, "held across transfer")
    pc = sleep(r, 0xfe49ce09, 20, calls[i:waits[1]])
    v.require(not r.load(HELD), "released before status")
    until(r, pc, SEND, *calls[waits[1]+1:-1])
    v.require(r.load(DRIVER) == int(replies[-1] == 2)
              and r.load(DRIVER+28) == replies[-1]
              and r.load(DONE) == MANAGER and r.load(HEAD) == MANAGER+40, "status before give")
    signal(r)
    worker = park(r)
    resume(r, manager)
    if replies[-1] == 1:
        until(r, 0xfe49d91f, 0xfe49d944, (0xfe3f4508, (12,), OUT))
        order(r, MANAGER, WORKER)
        v.require(r.load(OUT) == 27 and r.load(Q) == CLIENT and not r.load(QUEUE)
                  and r.load(CURRENT) == MANAGER and not r.load(DONE+8), "27 before open")
        until(r, 0xfe49d945, SWITCH, origin(r, 40), (PROGRAM, stamp(15040), 0))
        v.require(r.load(CURRENT) == WORKER and r.load(DONE) == MANAGER
                  and r.load(HEAD) == MANAGER+40 and r.load(Q) == CLIENT
                  and (r.load(MANAGER+52), r.load(MANAGER+56)) == stamp(15040),
                  "renewed wait for 27")
        return worker
    publish(r)
    open_client(r, client)
    return worker


def exercise(r):
    worker = opened(r, "receive", (0x10001, 3, 0, 2))
    client = scan(r, enable(r, worker, 40))
    v.require((r.load(CLIENT+52), r.load(CLIENT+56)) == stamp(10040), "fresh deadline")
    wake(r)
    finish(r, client)


def paths(rom):
    for stop, (outgoing, incoming, count) in COUNTS.items():
        for words in ((1,), (2,), (0, 2), (0x10001, 3, 0, 2)):
            r = Replay(rom)
            opened(r, stop, words)
            total = count-12+14*len(words)
            print("PASS: drop", stop, "blocks", outgoing, incoming, "registers", total,
                  "status", words, "sleep ms", 40)


if __name__ == "__main__":
    run("v310", exercise, [], "64 paired sleep setups through command 22 and client enable")
    paths(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
