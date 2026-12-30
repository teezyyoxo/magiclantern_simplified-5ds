# SPDX-License-Identifier: GPL-2.0-or-later
"""V107. Order the client status read and command 26 on either side of the wait."""
from unicorn.arm_const import UC_ARM_REG_SP

from test_services import STACK
from test_startup_usb_client_gate import DECODE, LOOP, RECORD, supply
from test_startup_usb_client_start import (DRIVER, LOG, OUT, TABLE, WAIT, enable, post, segment)
from test_startup_usb_dispatch import FREE, NEXT, RECEIVE, SIGNAL
from test_startup_usb_status import NATIVE, services
from test_usb_replay import run, v

DISPATCH = 0xfe49d34a
EVENT = (LOG, (50, 3), 0)


def client(r, number):
    enable(r)
    r.code.extend([*NATIVE, (DISPATCH, 0xfe49d5a2), (0xfe49ce90, 0xfe49cebc),
                   (0xfe57289e, 0xfe572916), (0xfe310cde, 0xfe310d0c),
                   (0xfe310fa8, 0xfe310fda), (0xfe49dcc8, 0xfe49dd32), (0xfe49c67c, 0xfe49c6fa)])
    r.store(DRIVER+48, OUT+512)
    r.store(DRIVER+28, 2)
    r.store(TABLE+16, 1)
    r.store(RECORD+44, 0)
    r.store(RECORD+48, 0)
    supply(r, number)


def dispatch(r, command, calls):
    def take(handle, dest, timeout):
        v.require(r.load(OUT) == command, "queued command")
        r.store(dest, OUT)
        return 0

    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-4096)
    segment(r, DISPATCH+1, NEXT, [
        (RECEIVE, (72, None, 0), take), (FREE, (OUT,), 0), *calls])
    r.cpu.context_restore(saved)


def run26(r, word):
    dispatch(r, 26, [*services((word,)), (SIGNAL, (71,), 0)])
    v.require(r.load(DRIVER+28) == word and r.load(DRIVER) == word-1, "sampled status")


def exercise(r):
    for early in (True, False):
        client(r, 11)
        segment(r, DECODE+1, 0xfe49dce2, [EVENT, *post(r, 26)])
        if early:
            run26(r, 1)
        tail = [(0xfe3062bc, (96, 0xffffffff), 0), EVENT]
        if early:
            tail.extend([*post(r, 27), WAIT])
        else:
            tail.append((0xfe310cda, (), 0))
        segment(r, 0xfe49dce3, LOOP, [WAIT, *tail])
        selected = (r.load(RECORD+44), r.load(RECORD+48))
        v.require(selected == ((0, 1) if early else (1, 2)), "branch selected")
        if not early:
            run26(r, 1)
            v.require((r.load(RECORD+44), r.load(RECORD+48)) == selected, "no revision")


if __name__ == "__main__":
    run("v107", exercise, [], "128 command 26 dispatches with 64 early and 64 late status changes")
