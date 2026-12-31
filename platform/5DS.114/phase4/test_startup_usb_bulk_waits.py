# SPDX-License-Identifier: GPL-2.0-or-later
"""V361–370. Run both bulk interrupt waits and resume the USB setup caller."""
from pathlib import Path
import sys

from test_services import REGS, Replay, STOP
from test_startup_usb_bulk_worker import (BUS, CALL, CHANNEL, CURRENT, DATA, DMA,
                                          DONE, EVENT, HEAD, HELD, LIMIT, LINE, MANAGER, POLL_READY,
                                          PORT, POST, PRIVATE, RATE, RESTART, SCAN, SECOND, STAGES,
                                          TAKE, WORKER, advance, note, pick, prefix, recycling,
                                          released, service, until)
from test_startup_usb_bulk_worker import STOP as HALT
from test_startup_usb_controller_bus import DEST, HANDLE, MAIL, RECEIVE, RING
from test_startup_usb_controller_poll import (BULK, DELETE, IDLE, IN, PROGRAM, REARM, SEND, SLEEP,
                                             SWITCH, TOKEN, UC_ARM_REG_LR, idle_call, open_client,
                                             origin, park, publish, resume, signal, stamp)
from test_startup_usb_gate_timer import STACK, UC_ARM_REG_SP
from test_usb_replay import bundle, run, v, verify_v33

RX_TAKE, TX_TAKE, CTRL_TAKE = 0xfe3de3ce, 0xfe3de660, 0xfe3ded38
IRQ, DMA_IRQ = 0xfe3dfda5, 0xfe3dfdd7


def start(r, stage):
    frames = pick(r, stage)
    r.code.extend([(IRQ-1, 0xfe3dfe78), (0xfe3dffe8, 0xfe3e0000)])
    r.store(BUS+0x60, 0)
    r.store(BUS+0x64, 0)
    rx = stage == "receive"
    until(r, CALL+1, RX_TAKE if rx else TX_TAKE, *prefix(rx))
    v.require(r.load(CHANNEL) == STAGES[stage][2] and r.load(CHANNEL+4) == 1024
              and r.load(CHANNEL+16) == (0x39 if rx else 0x3d)
              and r.load(CHANNEL+24) == 3, "DMA programmed")
    return frames


def interrupt(r, control, error=False):
    r.store(CURRENT+4, 1)
    r.store((PORT if control else CHANNEL)+(16 if control else 20), 2 if error else 1)
    if error and control:
        r.cpu.reg_write(UC_ARM_REG_SP, STACK-12288)
        r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
        until(r, IRQ, STOP, note(22))
    else:
        idle_call(r, IRQ if control else DMA_IRQ)
    r.store(CURRENT+4, 0)
    v.require(r.load(BUS+(16 if control else 20)) == int(error), "interrupt status")


def wait(r, site, now, response):
    control = site == CTRL_TAKE
    obj = LINE if control else SECOND
    interval = 1002 if site == TX_TAKE else 1000
    due = now+interval
    v.require(tuple(r.cpu.reg_read(reg) for reg in REGS[:2])
              == (EVENT if control else DATA, interval), "wait arguments")
    until(r, site+1, SWITCH, origin(r, now), (PROGRAM, stamp(due), 0))
    v.require(r.load(obj) == DMA and r.load(CURRENT) == IDLE and r.load(HEAD) == DMA+40
              and r.load(PRIVATE) == WORKER and r.load(DONE) == MANAGER, "nested wait")
    frame = r.cpu.context_save()
    timeout = response == "missing"
    if timeout:
        service(r, due-1, IDLE, due)
        service(r, due, DMA, LIMIT)
    else:
        interrupt(r, control, response == "error")
        service(r, due-1, DMA, due)
    r.cpu.context_restore(frame)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), site+4,
          *([] if timeout else [(REARM, stamp(LIMIT), 0)]))
    v.require(r.cpu.reg_read(REGS[0]) == (9 if timeout else 0) and not r.load(obj)
              and not r.load(obj+8) and r.load(HEAD) == MANAGER+40, "wait result")
    return due if timeout else due-1


def cycle(r, stage, data="ready", control="ready"):
    frames = start(r, stage)
    rx = stage == "receive"
    now = wait(r, RX_TAKE if rx else TX_TAKE, 20, data)
    failed = data != "ready"
    pc = (RX_TAKE if rx else TX_TAKE)+5
    if failed:
        tail = [note(22), note(22), *([] if rx else [*HALT, *RATE]), *RESTART]
    elif rx:
        tail = [note(22)]
    else:
        until(r, pc, CTRL_TAKE, *RATE)
        now = wait(r, CTRL_TAKE, now, control)
        pc = CTRL_TAKE+5
        failed = control != "ready"
        tail = [note(6), *RESTART] if failed else [POLL_READY]
    advance(r, pc, SCAN, [*tail, *recycling(failed)])
    released(r, STAGES[stage][2], failed)
    return frames, now


def park_dma(r):
    # Separate scheduler mailbox, as in V330. No second transfer is offered.
    r.store(0x46bc, 4)
    r.cpu.mem_write(MAIL, bytes(44))
    for offset, value in ((16, 1), (20, RING), (36, 0x10000)):
        r.store(MAIL+offset, value)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    for reg, value in zip(REGS, (HANDLE+4, DEST, 0)):
        r.cpu.reg_write(reg, value)
    until(r, RECEIVE, SWITCH)
    v.require(r.load(CURRENT) == WORKER and r.load(MAIL) == DMA, "USB driver selected")


def continuation(r, frames, now, failed, accepted):
    client, manager, worker, calls = frames
    inbound = calls[0][0] == IN
    park_dma(r)
    r.cpu.context_restore(worker)
    pc = 0xfe3def80 if inbound else 0xfe3df0a4
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), pc)
    v.require(not r.cpu.reg_read(REGS[0]) and r.load(HEAD) == MANAGER+40
              and r.load(HEAD+4) == MANAGER+40, "private wait returned")
    after = 0xfe49cbdc if inbound else 0xfe49c9ee
    until(r, pc+1, after, (DELETE, (TOKEN,), 0))
    v.require(r.cpu.reg_read(REGS[0]) == int(failed), "wrapper status at caller")
    r.code = [(a, b) for a, b in r.code if not any(a <= pc < b for pc in (BULK, IN))]
    if inbound and not accepted:
        # Preserve the transfer tail, reject the reply and skip the payload.
        release = next(j for j, (pc, _, _) in enumerate(calls) if pc == 0xfe3f44c8)
        v.require(calls[release+4][0] == 0xfe3ddc38, "four releases before the paired end")
        calls[3:release+4] = [(0xfe3f4530, (49, 6), 0), (0xfe3f4530, (49, 3), 0),
                              *calls[release:release+4], (0xfe3f4530, (49, 6), 0)]
    i = next(j for j, (pc, _, _) in enumerate(calls) if pc == SLEEP)
    advance(r, after+1, SWITCH, [*calls[1:i], origin(r, now), (PROGRAM, stamp(now+20), 0)])
    v.require(not r.load(HELD) and r.load(CURRENT) == IDLE, "post-transfer sleep")
    saved = r.cpu.context_save()
    service(r, now+20, WORKER, LIMIT)
    r.cpu.context_restore(saved)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), SEND, *calls[i+1:-1])
    signal(r)
    park(r)
    resume(r, manager)
    r.code.append((POST, POST+4))
    publish(r)
    open_client(r, client)


def complete(r, stage, data, control="ready", accepted=True):
    frames, now = cycle(r, stage, data, control)
    if stage == "receive" and accepted:
        # Supply the response bytes independently of the worker result.
        _, args, answer = frames[3][0]
        answer(*args)
    failed = data != "ready" or control != "ready"
    continuation(r, frames, now, failed, accepted)
    return now+20


def exercise(r):
    v.require(complete(r, "receive", "missing", accepted=False) == 1040, "receive clock")


def sweep(rom):
    for stage in STAGES:
        if stage == "receive":
            for data in ("ready", "missing", "error"):
                for accepted in (False, True):
                    end = complete(Replay(rom), stage, data, accepted=accepted)
                    v.require(end == (1040 if data == "missing" else 1039), "receive duration")
                    print("PASS: receive", data, "accepted bytes", accepted, "open at", end)
        else:
            for data, control, expected in (("ready", "ready", 2040), ("ready", "missing", 2041),
                                            ("ready", "error", 2040), ("missing", "ready", 1042),
                                            ("error", "ready", 1041)):
                end = complete(Replay(rom), stage, data, control)
                v.require(end == expected, "send duration")
                print("PASS: send", stage, data, control, "open at", end)


if __name__ == "__main__":
    run("v370", exercise, [], "64 receive timeouts through callback, rejected reply and status 2")
    sweep(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
