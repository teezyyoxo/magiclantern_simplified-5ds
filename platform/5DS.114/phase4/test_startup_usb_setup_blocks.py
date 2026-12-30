# SPDX-License-Identifier: GPL-2.0-or-later
"""V87. Compare both mode-3 setup block requests and callback waits."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import REGS, STACK, STOP
from test_startup_usb_access_budget import (BLOCK, BUS, CREATE, DELETE, GET, GIVE, POST, REPORT,
                                            SET, SPACE, TAKE, WAKE, setup)
from test_startup_usb_bus_worker import segment as run_segment
from test_startup_usb_setup_receive import IN
from test_startup_usb_setup_send import BUFFER, OUT
from test_usb_replay import run, v

COPY, CALLBACK = 0xfe3f44e8, 0xfe3dd5de
REQUESTS = {IN: (0xfe3de2a9, 60000, 0x70a), OUT: (0xfe3de8cb, 0, 0x726)}


def segment(r, entry, end, calls):
    # The menu may already have translated a service entry. Let the
    # explicit stop hook run before treating it as another call.
    r.code.append((end, end+1))
    try:
        run_segment(r, entry, end, calls)
    finally:
        r.code.pop()


def block(r, service, result):
    handler, timeout, diagnostic = REQUESTS[service]
    handle = 70 if service == IN else 71
    args = (BUFFER, 1024, 1, 3)
    cpu = r.cpu
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    for reg, value in zip(REGS, args):
        cpu.reg_write(reg, value)

    def supply(value):
        def put(pool, where):
            r.store(where, value)
            return 0
        return put

    def copy(dest, src, length):
        cpu.mem_write(dest, bytes(cpu.mem_read(src, length)))
        return dest

    segment(r, service | 1, TAKE, [
        (CREATE, (None, 0), handle), (WAKE, (), 0), (GET, (56, None), supply(BLOCK)),
        (SPACE, (56, None), supply(3)), (COPY, (BLOCK, None, 28), copy),
        (POST, (54, BLOCK), 0), (SET, (51, 1), 0)])
    context = r.load(BLOCK+24)
    v.require([r.load(BLOCK+i) for i in range(0, 24, 4)] == [handler, *args, CALLBACK+1]
              and context == STACK-32 and r.load(context+4) == handle
              and (cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])) == (handle, timeout),
              "mode 3 descriptor and wait")
    if result is None:
        # Observe the report boundary only. Never supply a return from it.
        segment(r, TAKE+1, REPORT, [(TAKE, (handle, timeout), 9)])
        v.require(cpu.reg_read(REGS[2]) == diagnostic, "wait diagnostic")
        return
    waiting = cpu.context_save()
    cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
    cpu.reg_write(REGS[0], result)
    cpu.reg_write(REGS[1], context)
    segment(r, r.load(BLOCK+20), STOP, [(GIVE, (handle,), 0)])
    v.require(r.load(context) == result, "callback storage")
    cpu.context_restore(waiting)
    segment(r, TAKE+1, STOP, [(TAKE, (handle, timeout), 0), (DELETE, (handle,), 0)])
    v.require(cpu.reg_read(REGS[0]) == result and cpu.reg_read(UC_ARM_REG_SP) == STACK,
              "block return")


def exercise(r):
    setup(r)
    for offset, value in ((36, 54), (40, 55), (44, 56), (52, 0)):
        r.store(BUS+offset, value)
    r.code = [(0xfe3dee64, 0xfe3defa0), (OUT, OUT+96), (CALLBACK, CALLBACK+8)]
    for service in REQUESTS:
        for result in (0, 7, None):
            block(r, service, result)


if __name__ == "__main__":
    run("v87", exercise, [], "256 block callback returns and 128 wait diagnostics")
