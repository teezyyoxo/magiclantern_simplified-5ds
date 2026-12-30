# SPDX-License-Identifier: GPL-2.0-or-later
"""V69. Follow the shared completion into the next USB selection and worker turn."""
from test_services import Replay
from test_startup_usb_late import (ARM_TIMER, CLEAR, COUNT, CURRENT, DONE, DRIVER, FLAG, HEAD, LOCK,
                                   MODE, MSG, NEXT, QUEUE, RING, SEND_RETURN, SENDER, STOP, SWITCH,
                                   TWO, WAIT, WAKE, Late, services, v)
from test_startup_usb_status import NATIVE, STATUS
from test_usb_replay import run

READ_STATUS = 0xfe49dcc8


def readback(r):
    if not any(lo <= DRIVER <= hi for lo, hi, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0xa000, 4096)
    r.code = [*NATIVE, (READ_STATUS, READ_STATUS+6)]
    r.store(DRIVER+68, 0)
    for previous, replies, expected in ((2, (1,), 1), (1, (2,), 2), (2, (2,), 2),
                                        (2, (3, 3, 3, 3), 2), (1, (), 1)):
        r.store(DRIVER, 0)
        r.store(DRIVER+28, previous)
        Replay.call(r, READ_STATUS | 1, (), previous)
        failed = int(bool(replies) and replies[-1] not in (1, 2))
        Replay.call(r, STATUS | 1, (), failed, *services(replies), limit=5000)
        Replay.call(r, READ_STATUS | 1, (), expected)
        v.require(r.load(DRIVER) == int(replies == (2,)), "status side effect")


class Selection(Late):
    after_suspend = True
    worker_first = False
    reply = 2

    def turn(self):
        # Keep the worker context at each new receive boundary, including 25.
        cpu = self.cpu
        sender = cpu.context_save()
        cpu.context_restore(self.driver)
        self.slice(NEXT | 1, 0xfe49d358)
        self.slice(0xfe49d359, NEXT)
        self.driver = cpu.context_save()
        cpu.context_restore(sender)

    def worker_turn(self):
        # Preserve the sender registers across both driver and DMA dispatch.
        sender = self.cpu.context_save()
        self.turn()
        self.store(CURRENT+4, 0)
        self.inject(0x80000a97)
        v.require(self.load(CURRENT) == TWO, "next DMA wake")
        self.slice(self.start_task(TWO), SWITCH)
        self.save_worker()
        self.cpu.context_restore(sender)
        v.require(self.load(CURRENT) == SENDER and self.worker == [WAKE, CLEAR, WAIT]*2
                  and self.frees == [24, 25, 24] and self.load(QUEUE+16) == 10
                  and self.load(DONE+8) == 1 and self.load(DRIVER+28) == self.reply,
                  "second selection completed")

    def check_end(self):
        super().check_end()
        pending = int(not self.worker_first)
        v.require(self.load(DRIVER+28) == 2 and self.load(DONE+8) == pending,
                  "status retained through cleanup")
        self.inputs = iter(services((self.reply,)))
        self.enter(0xfe2db0a7)
        v.require(self.load(MSG) == 24 and self.load(RING+8) == MSG
                  and self.load(QUEUE+16) == 0x1000a and self.load(DONE+8) == pending
                  and not self.load(LOCK+8) and not self.load(MODE), "second selection queued")
        if self.worker_first:
            self.worker_turn()
        self.slice(SEND_RETURN | 1, 0xfe49d930)
        v.require(self.results[-1] == (0xfe49d91e, 0, 0) and not self.load(DONE+8)
                  and self.load(DRIVER+28) == 2 and self.load(QUEUE+16) >> 16 == pending,
                  "status at read")
        self.slice(0xfe49d931, STOP)
        v.require(self.load(MODE) == 2 and self.load(LOCK+8) == 1
                  and self.callbacks[-1] == (ARM_TIMER, 2) and len(self.callbacks) == 3
                  and not self.load(DONE+8) and self.frees.count(24) == 2-pending,
                  "timer registration and queue order")
        if not self.worker_first:
            self.worker_turn()
        v.require(self.load(DRIVER+28) == self.reply and self.load(MODE) == 2
                  and self.load(DRIVER) == int(self.reply == 2) and self.load(DONE+8) == pending
                  and self.load(DRIVER+56) == self.load(FLAG) == 1 and not self.load(HEAD)
                  and self.load(COUNT) == self.before and next(self.inputs, None) is None,
                  "mode and final status")
        self.checked = True


class Drained(Selection):
    worker_first = True


class Changed(Selection):
    reply = 1


if __name__ == "__main__":
    run("v69", readback, [Drained, Selection, Changed],
        "320 status readbacks, 12 repeated selections and 4 changed replies after selection")
