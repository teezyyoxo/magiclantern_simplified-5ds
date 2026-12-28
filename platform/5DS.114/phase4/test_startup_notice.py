# SPDX-License-Identifier: GPL-2.0-or-later
"""V49. Separate a stage-zero serial request from the supplied presence frame."""
from itertools import product
from pathlib import Path
import sys

from test_receiver_reply import GATE, TX_TABLE
from test_startup_dual import (BUSY, FLAGS, GO, IN, LEVEL, MREQ, OUT, REQUEST, RX, SIO3, WORD,
                               Dual, bundle, expected_pixels, stock, v, verify_v33)


class Notice(Dual):
    scenario = "both"
    order_tx = "sent"

    def initial_steps(self):
        steps = super().initial_steps()
        # The earlier replay bounds this call. Execute it at the original
        # stage-zero site with the initialized gate or a disabled control.
        self.copy(GATE, 0xfeeaa720+GATE-0x4000, 4)
        v.require(self.load(GATE) == 1 and not self.load(GATE-4), "initial gate")
        self.code.extend([(0xfe54b65a, 0xfe54b6ba), (0xfe323c46, 0xfe323cae)])
        index = steps.index((0xfe54b65a, (), 0))
        if self.order_tx == "off":
            self.store(GATE, 0)
            steps.pop(index)
        else:
            steps[index:index+1] = [(0xfe3f4440, (), 0x99), (0xfe3f4528, (None, None, 4), self.copy),
                                    (0xfe3f3daa, (0x99,), 0)]
        return steps

    def transmit(self):
        self.store(LEVEL, 0)
        self.store(BUSY, 0)
        self.irq(REQUEST, (0xfe52a4cc, (3,), 0))
        v.require(self.ops == [(OUT, 0x604), (GO, 1)], "first outgoing word")
        for i in range(3):
            self.store(GO, 0)
            self.store(IN, 0)
            calls = [(0xfe52a552, (3,), 0)] if i == 2 else []
            self.irq(WORD, *calls)
            clocks = [] if i == 2 else [(OUT, 0x200 if not i else 0), (GO, 1)]
            v.require(self.ops == [(BUSY, 0), *clocks], "transmit clock")
        v.require(self.trace == [MREQ-1]+[SIO3-1, 0xfe323b46]*3 and self.load(RX+16) == 1
                  and not self.load(RX+20) and self.load(self.load(RX+44)) == 0xd0002
                  and not self.load(0x5118), "transmit result")
        self.trace.clear()

    def serial_presence(self):
        addr = self.load(TX_TABLE)
        if self.order_tx == "off":
            v.require(not self.load(RX+12) and not self.load(RX+16), "disabled sender")
        else:
            v.require(self.load(RX+12) == 1 and not self.load(RX+16)
                      and self.cpu.mem_read(addr+2, 7) == bytes((1, 6, 6, 4, 2, 0, 0))
                      and self.load(self.load(RX+44)) == 0xc0003, "serial enqueue")
        if self.order_tx == "sent":
            self.transmit()
        super().serial_presence()
        self.trace.clear()
        if self.order_tx == "queued":
            v.require(not self.load(RX+16), "presence advanced sender")
            self.transmit()
        v.require(self.load(RX+4) == self.load(self.manager_addr+24) == 1, "notice pending")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = 0
    for order in ("sent", "queued", "off"):
        class Probe(Notice):
            order_tx = order

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            complete += 1
        print("PASS:", order, "16 starts, supplied kind 13, both drive replies")
    v.require(complete == 48, "notice coverage")
    print("PASS: 48 starts, 48 verified menus after supplied presence")
    print("LIMIT: supplied serial levels, words, ordering and device services. No peer response inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
