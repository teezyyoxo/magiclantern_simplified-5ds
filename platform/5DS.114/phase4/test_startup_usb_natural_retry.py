# SPDX-License-Identifier: GPL-2.0-or-later
"""V288. Compare the same kind 1 callback after the client has enabled."""
from test_startup_usb_client_queue import posted
from test_startup_usb_handoff_empty import MESSAGE
from test_startup_usb_handoff_reply import PACK
from test_startup_usb_natural_queue import CLIENT, FIRST, UC_ARM_REG_LR, WORKER, irq, order
from test_startup_usb_natural_return import (ACCESS, CALLBACK, CURRENT, DONE, FREE, HANDLE, LOG,
                                            NEXT, OWNER, PIN, Q, RECORD, REPLY, WRITE, sample,
                                            until)
from test_usb_replay import run, v


def late(r):
    client, worker = irq(r)
    r.cpu.context_restore(worker)
    r.code.extend([(HANDLE, 0xfe49d236), (CALLBACK, 0xfe5721c2), (0xfe2dcfc8, 0xfe2dcfd4),
                   (0xfe31161e, 0xfe311624)])
    r.store(PIN, 0x10000)
    r.store(RECORD+60, 0)
    until(r, r.cpu.reg_read(UC_ARM_REG_LR), CALLBACK, (FREE, (FIRST,), 0), sample(24, REPLY),
          (LOG, (49, 1), 0), (OWNER, (), PIN), sample(24, REPLY), sample(25, 1), sample(26, 0),
          sample(27, 0), sample(28, 0), (ACCESS, (WRITE, 24, REPLY), 0))
    v.require(r.load(RECORD+36) == 1, "enabled at callback")
    until(r, CALLBACK+1, PACK, (LOG, (50, 3), 0))
    calls = posted(r, MESSAGE, 10)
    until(r, PACK+1, NEXT, *calls[:3], calls[-1], sample(29, 0))
    order(r, WORKER, CLIENT)
    v.require(r.load(MESSAGE) == 10 and not r.load(Q) and r.load(CURRENT) == WORKER
              and r.load(RECORD+60) == 1 and not r.load(DONE+8), "packet 10 without credit")
    return client


def exercise(r):
    late(r)


if __name__ == "__main__":
    run("v288", exercise, [], "64 later kind 1 replies generating packet 10 without a setup timeout or resume")
