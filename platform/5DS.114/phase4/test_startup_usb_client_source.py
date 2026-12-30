# SPDX-License-Identifier: GPL-2.0-or-later
"""V105. Separate the status write from the caller's state callback."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP

from test_services import Replay, STACK, STOP
from test_startup_usb_client_queue import (DRIVER, PACKET, TRACE, posted, start)
from test_startup_usb_client_start import BUILDER, REPORT, TAKE, post, segment
from test_startup_usb_dispatch import SIGNAL
from test_startup_usb_status import NATIVE, STATUS, services
from test_usb_replay import run, v

CALLER, CONTINUE = 0xfe49d8e4, 0xfe49d930


def exercise(r):
    for status in (1, 2):
        start(r, 0, 0)
        r.code.extend([*NATIVE, *BUILDER, (CALLER, 0xfe49d98c), (0xfe49ddf0, 0xfe49ddfe)])
        for offset, value in ((12, 1), (16, 70), (20, 71), (24, 72), (44, 0), (56, 1), (68, 0)):
            r.store(DRIVER+offset, value)
        cpu = r.cpu
        cpu.reg_write(UC_ARM_REG_LR, STOP+1)
        cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
        segment(r, CALLER+1, REPORT, [(TAKE, (70, 180000), 0), *post(r, 24),
                                      (TAKE, (71, 15000), 9)])
        v.require(cpu.reg_read(UC_ARM_REG_LR) == CONTINUE+1, "report continuation")
        saved = cpu.context_save()
        Replay.call(r, STATUS+1, (), 0, *services((status,)))
        v.require(r.load(DRIVER) == status-1 and r.load(DRIVER+28) == status
                  and [r.load(PACKET+i) for i in (0, 64)] == [3, 3], "status without a post")
        # Returning from the report is an explicit comparison, not a recovery source.
        cpu.context_restore(saved)
        calls = [*post(r, 27), (TAKE, (71, 15000), 0)] if status == 1 else [
            (TRACE[0], (50, 1, None, 1), 0), *posted(r, PACKET+128, 2)]
        segment(r, CONTINUE+1, STOP, [*calls, (SIGNAL, (70,), 0)])
        v.require(cpu.reg_read(UC_ARM_REG_SP) == STACK-4096, "caller returned")


if __name__ == "__main__":
    run("v105", exercise, [], "128 late status writes, 64 open notifications and 64 command 27 posts")
