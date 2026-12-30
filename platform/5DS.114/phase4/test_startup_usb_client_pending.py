# SPDX-License-Identifier: GPL-2.0-or-later
"""V124. Follow alternate message 11 through status sampling and the next close."""
from test_startup_usb_client_queue import posted
from test_startup_usb_client_sender import (ALT, DECODE, ENTER, EVENT, GIVE, LEAVE, LOG, LOOP,
                                            PACKET, RECORD, STACK, STOP, TAKE, UC_ARM_REG_LR,
                                            UC_ARM_REG_SP, message, opened, receive, segment, state)
from test_startup_usb_driver_cycle import EVENT as DECISION, WAIT, dispatch, post, run26
from test_startup_usb_driver_close import shutdown
from test_usb_replay import run, v

LOCK, UNLOCK = (TAKE, (101, 0), 0), (GIVE, (101,), 0)


def sample(r, word):
    opened(r)
    r.code.extend([(EVENT, 0xfe32468e), (0xfe310fa8, 0xfe310fda), (0xfe310cda, 0xfe310cde),
                   (0xfe324536, 0xfe3245c2), (0xfe323edc, 0xfe323ede)])
    r.store(ALT+4, 0)
    r.store(ALT+56, 0xfe323edd)
    r.store(ALT+60, 0)
    saved = r.cpu.context_save()
    r.cpu.reg_write(UC_ARM_REG_SP, STACK-8192)
    r.cpu.reg_write(UC_ARM_REG_LR, STOP+1)
    segment(r, EVENT+1, STOP, [(LOG, (49, 1), 0), LOCK, *message(r, 11), (0xfe4dd5e0, (), 0),
                               *([ENTER, LEAVE]*4), UNLOCK])
    r.cpu.context_restore(saved)
    receive(r, 11)
    segment(r, DECODE+1, 0xfe49dce2, [DECISION, *post(r, 26)])
    run26(r, word)
    tail = [WAIT, (0xfe3062bc, (96, 0xffffffff), 0), DECISION]
    if word == 1:
        segment(r, 0xfe49dce3, 0xfe49dd14, [*tail, *post(r, 27)])
        dispatch(r, 27, shutdown(False))
        segment(r, 0xfe49dd15, LOOP, [WAIT])
        v.require(state(r) == (1, 1, 1, 2) and not r.load(RECORD+44)
                  and r.load(RECORD+48) == 1 and r.load(PACKET) == 0xa5a5a5a5, "stay on 1")
    else:
        segment(r, 0xfe49dce3, LOOP, [*tail, LOCK, *([ENTER, LEAVE]*6), (0xfe496ec2, (42, 0), 0),
                                      (LOG, (50, 1, None, 0), 0), *posted(r, PACKET, 3), UNLOCK])
        v.require(state(r) == (1, 1, 2, 2) and r.load(RECORD+44) == 1
                  and r.load(RECORD+48) == 2 and r.load(PACKET) == 3, "pending switch to 2")


def exercise(r):
    sample(r, 1)
    sample(r, 2)


if __name__ == "__main__":
    run("v124", exercise, [], "128 alternate samples with 64 command 27 waits and 64 pending switches")
