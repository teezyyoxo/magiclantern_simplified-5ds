# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Delay a normal stop on the cooperative display wait path."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP
from test_owner_limits import Late, LOCK, RW
from test_ownership import (GUI, LOG, Owned, QUEUE, REQUEST, bundle, expected_pixels, neutral,
                            snapshot, stock, v, verify_v29)
from test_v10 import DISPLAY, GUI_TOP, words


class Waiting(Late):
    register_early = True

    def start(self, pixels):
        Owned.start(self, pixels)
        self.protect_ring(RW)
        receive, steps = self.event(0, 8)
        # Pause an ordinary dispatch inside the scoped wait installation.
        self.drive(None, 0xfe2fc618, [receive, *LOCK, steps[0]])
        v.require(self.load(DISPLAY+0x24) == self.s["gui_wait"], "missing wait scope")
        self.enqueue_stop()
        self.check_event()
        self.protect_ring(UC_PROT_READ)
        self.code.extend([(0x186e, 0x1876), (0x1ada, 0x1aee), (0xfe333994, 0xfe3339b8)])

    def poll(self, address, number):
        depth = self.load(GUI+12)

        def timeout(handle, mask, flags, dest, interval):
            v.require(self.cpu.mem_read(interval, 8) == words(0, 50000000), "wrong wait interval")
            return -2

        def receive(queue, dest):
            self.store(dest, address)
            return 0

        def forward(prop, zero, obj, size):
            v.require(self.load(obj) == self.s["stop_reply"] and self.load(obj+4) == number,
                      "incorrect controller identity")
            self.messages[number] = prop, zero, obj
            return 0

        # Supply the display timeout and nonblocking receive at their service
        # boundaries. Run the compiled wait with the stock caller's return PC.
        calls = [(0x1ba8, (self.load(0xed98) >> 1, 1, 0, None, None), timeout),
                 (0xfe3f42e0, (QUEUE, None), receive)]
        if number:
            calls.extend([(LOG, (0x84, 1), 0), (0xfe513238, (0x1000014e, 0, None, 3), forward)])
        self.pending = deque(calls)
        cpu = self.cpu
        cpu.context_restore(self.saved)
        cpu.reg_write(UC_ARM_REG_SP, GUI_TOP-512)
        cpu.reg_write(UC_ARM_REG_R0, DISPLAY)
        cpu.reg_write(UC_ARM_REG_LR, 0xfe3f4831)
        self.stop_at = 0xfe3f4830
        cpu.emu_start(self.s["gui_wait"], 0, count=10000)
        self.stop_at = None
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe3f4830 and cpu.reg_read(UC_ARM_REG_R0) == 9 and
                  not self.pending and self.load(GUI+12) == depth-1 and not self.releases and
                  not self.fifo and self.ring() == self.frozen, "timeout or GUI ownership changed")

    def delayed(self, order):
        first = self.trailer
        if order == "controller":
            self.poll(self.event_ptr, 1)
        self.begin_cancel(0, False)
        self.reissue_normal(REQUEST, first, 0)
        if order == "queued":
            self.poll(self.first, None)
        else:
            self.reply(1, False)
        v.require(self.ids() == (2, 2, 1, 0) and self.load(REQUEST+32) == 0x8000 and not self.fifo,
                  "stale wait callback advanced replacement")
        self.poll(self.event_ptr, 2)
        self.reply(2, True)
        v.require(self.ids() == (2, 0, 2, 0) and not self.load(REQUEST+32) and list(self.fifo) == [0]
                  and not self.messages and not self.releases and self.ring() == self.frozen and
                  not self.writes and not self.handoffs, "wrong completion during display wait")


def main(out, rom, dest=None, *, profile=verify_v29):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for order, thumb, first in product(("queued", "controller"), (False, True), (0, 1)):
        if dest and (thumb or first):
            continue
        r = Waiting(data, packets, thumb, first, True)
        r.begin_test(pixels)
        r.delayed(order)
        if dest:
            snapshot(r, pixels, dest, "wait-owner-"+order, profile.TAG)
        print("PASS: display wait", order, "thumb" if thumb else "arm", first)
    print("LIMIT: modeled display backlog and service returns. Stops inside the wait.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
