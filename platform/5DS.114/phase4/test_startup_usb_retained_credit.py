# SPDX-License-Identifier: GPL-2.0-or-later
"""V1111–1120. Carry the USB interrupt through command 27, stop and client retirement."""
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R7, UC_ARM_REG_SP

from test_services import REGS, Replay
from test_startup_usb_client_queue import TRACE, posted
from test_startup_usb_gate_ready import REARM
from test_startup_usb_gate_review import (CLOCK, DECODE, FRESH, HEAD, OUT, PROGRAM, RECORD,
                                          SIGNAL, order, post, state)
from test_startup_usb_handoff_close import STOP_PACKET, WAIT23
from test_startup_usb_handoff_decode import DECODED, DRIVER
from test_startup_usb_handoff_empty import MESSAGE
from test_startup_usb_handoff_expiry import REQUEST
from test_startup_usb_handoff_record import CLOSE
from test_startup_usb_handoff_reply import CALLBACK, PACK
from test_startup_usb_handoff_return import RETURN27, TAKE27
from test_startup_usb_manager_return import restore
from test_startup_usb_natural_delay import ALTERNATE, DISCONNECT, TEARDOWN, cleanup
from test_startup_usb_natural_start import BEGIN27, READY, writes
from test_startup_usb_natural_timer import MARKER, RELEASE
from test_startup_usb_priority_close import release
from test_startup_usb_recovery_compare import stamp, timer_origin
from test_startup_usb_registered_irq import (CLIENT, CURRENT, DONE, FREE, LOG, LOOP, NEXT, Q, QUEUE,
                                             SELECT, SWITCH, WORKER, exercise, interrupt, parked,
                                             recovery, reply, sample, until)
from test_usb_replay import bundle, run, v, verify_v33


def switch(r, frames, target):
    # The restore prologue also saves the outgoing task.
    task = WORKER if target == CLIENT else CLIENT
    sp, lr = r.cpu.reg_read(UC_ARM_REG_SP), r.cpu.reg_read(UC_ARM_REG_LR)
    v.require(r.cpu.reg_read(REGS[2]) == task+80, "outgoing task")
    resume = restore(r, target, frames)
    v.require(r.load(task+80) == sp-64 and r.load(sp-12) == lr, "saved stack")
    frames[task] = sp, lr, bytes(r.cpu.mem_read(sp-64, 64))
    return resume


def deliver(r, frames, credit):
    interrupt(r, frames, credit)
    reply(r, 1)
    v.require(r.load(DRIVER+72) == CALLBACK+1 and not r.load(RECORD+60), "registered callback")
    r.code.extend([(CALLBACK, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4), (0xfe31161e, 0xfe311624)])
    until(r, SELECT+1, PACK, (LOG, (50, 3), 0))
    batch = posted(r, MESSAGE, 10)
    until(r, PACK+1, NEXT, *batch[:3], batch[-1], sample(29, 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(MESSAGE) == 10 and r.load(RECORD+60) == 1 and not r.load(Q)
              and r.load(DONE+8) == credit, "message 10 with credit unchanged")
    until(r, NEXT+1, SWITCH)
    until(r, switch(r, frames, CLIENT), DECODE, *release(r, MESSAGE))
    v.require(r.load(r.cpu.reg_read(UC_ARM_REG_SP)+96) == 10 and r.load(MESSAGE) == 0xa5a5a5a5,
              "copied callback packet")


def wait(r, frames, pc, command, packet):
    now = 1000*r.load(recovery.CLOCK)+r.load(recovery.CLOCK+4)//1000000
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in (CLOCK, PROGRAM, REARM))]
    until(r, pc+1, SWITCH, timer_origin(r, now), (PROGRAM, stamp(now+10000), 0))
    v.require(r.load(DONE) == CLIENT and r.load(HEAD) == CLIENT+40
              and r.load(DONE+8) == 0xffffffff, "timed client wait")
    until(r, switch(r, frames, WORKER), DECODED)
    v.require(r.cpu.reg_read(UC_ARM_REG_R7) == command and r.cpu.reg_read(REGS[0]) == packet,
              "oldest driver envelope")


def completed(r):
    order(r, WORKER, CLIENT)
    v.require(r.load(CURRENT) == WORKER and not r.load(DONE) and not r.load(DONE+8)
              and r.load(HEAD) == CLIENT+40, "give made the client ready")


def close(r, frames, credit):
    r.code.extend([(0xfe57289e, 0xfe5728c2), (0xfe310cde, 0xfe310d0c), (REQUEST, 0xfe49dd32),
                   (BEGIN27, 0xfe49c6fa)])
    until(r, DECODE+1, REQUEST, (LOG, (50, 3), 0))
    until(r, REQUEST+1, TAKE27, post(r, 27)[0])
    order(r, CLIENT, WORKER)
    v.require(r.load(OUT) == 27 and r.load(DONE+8) == credit and not r.load(QUEUE)
              and [r.cpu.reg_read(reg) for reg in REGS[:2]] == [SIGNAL, 10000], "27 posted")
    if credit:
        until(r, TAKE27+1, RETURN27)
    else:
        wait(r, frames, TAKE27, 27, OUT)
        until(r, DECODED+1, NEXT, (FREE, (OUT,), 0), sample(24, READY), *writes())
        completed(r)
        until(r, NEXT+1, SWITCH)
        until(r, switch(r, frames, CLIENT), RETURN27, (REARM, (0, 0), 0))
    v.require(not r.cpu.reg_read(REGS[0]) and not r.load(DONE+8) and not r.load(HEAD)
              and r.load(QUEUE) == (0 if credit else WORKER), "27 wait returned")
    batch = posted(r, CLOSE, 3)
    until(r, RETURN27+1, LOOP, *batch[:3], batch[-1])
    v.require(r.load(Q+16) == 0x10010 and r.load(CLOSE) == 3 and state(r) == (2, 2, 1, 0),
              "self close")
    until(r, LOOP+1, DECODE, TRACE, *release(r, CLOSE))


def stop(r, frames, credit):
    r.code.extend([(0xfe310d6c, 0xfe310d94), (0xfe49d782, 0xfe49d7cc), (0xfe49df0c, 0xfe49df18)])
    v.require(not r.load(MARKER), "clear stop marker")
    until(r, DECODE+1, WAIT23, (0xfe2d5348, (RECORD+76, RECORD+80, RECORD+84), 0),
          (LOG, (49, 1), 0), (0xfe3f4508, (12,), STOP_PACKET))
    v.require(r.load(QUEUE+16) == 10+(credit << 16) and r.load(STOP_PACKET) == 23,
              "stop queued or delivered")
    if credit:
        wait(r, frames, WAIT23, 27, OUT)
        until(r, DECODED+1, NEXT, (FREE, (OUT,), 0), sample(24, READY), *writes())
        completed(r)
        v.require(not r.load(MARKER) and r.load(QUEUE+16) == 0x1000a, "stop still pending")
        until(r, NEXT+1, DECODED)
        v.require(r.cpu.reg_read(UC_ARM_REG_R7) == 23, "stop dequeued second")
    else:
        wait(r, frames, WAIT23, 23, STOP_PACKET)
    until(r, DECODED+1, NEXT, (FREE, (STOP_PACKET,), 0), (RELEASE, (49,), 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(MARKER) == 1 and r.load(DONE+8) == credit and not r.load(DONE),
              "stop completion")
    until(r, NEXT+1, SWITCH)
    r.code.extend(TEARDOWN)
    until(r, switch(r, frames, CLIENT), ALTERNATE, (REARM, (0, 0), 0), *DISCONNECT,
          *cleanup(r, FRESH, (42, 92, 96, 94), 90), TRACE)
    v.require(not r.load(HEAD) and r.load(DONE+8) == credit and not r.load(RECORD+32)
              and r.load(FRESH+80) == 0xa5a5a5a5 and state(r) == (2, 0, 0, 0), "retirement")


def trial(r, point, profile, credit):
    frames = parked(r, point, profile, int(profile == "late"), credit)
    deliver(r, frames, credit)
    close(r, frames, credit)
    stop(r, frames, credit)


if __name__ == "__main__":
    run("v1120", exercise, [], "64 USB vector controls before paired command retirement")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point in recovery.STAGES:
        for profile in ("ack", "late", "missing"):
            for credit in (0, 1):
                trial(Replay(rom), point, profile, credit)
                print("PASS: retired", point, profile, credit, "27 wakes", 23 if credit else 27,
                      "remaining", credit)
