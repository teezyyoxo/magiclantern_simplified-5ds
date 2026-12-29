# SPDX-License-Identifier: GPL-2.0-or-later
"""V52. Observe the local serial output of the V51 diagnostic through its final clock."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE

from test_peer_link import BUSY, GO, IN, MREQ, OUT, SIO, SIO3
from test_receiver import RX
from test_startup_report import (BUFFER, FLAGS, PNG, POSTER, SIGNAL, TX_TABLE, Defaults, Report,
                                 bundle, expected_pixels, neutral, snapshot, stock, v, verify_v33)
from test_startup_serial import RECEIVER

LEVEL, EDGE, EMPTY = SIGNAL+4, SIGNAL+8, SIGNAL+64
WORDS = (0x0806, 0x0303, 0x6501, 0)
START, END = (0xfe52a4cc, (3,), 0), (0xfe52a552, (3,), 0)
MODES = ("quiet", "partial", "complete", "disabled")


class Output(Report):
    def observe_port(self, cpu, access, addr, size, value, data):
        v.require(size == 4 and addr in (BUSY, GO, OUT), "unexpected output")
        self.port_writes.append((addr, value))

    def edge(self, *steps):
        self.store(LEVEL, 0)
        self.store(BUSY, 0)
        self.port_writes.clear()
        Defaults.call(self, MREQ, (), None, *steps)

    def deliver_report(self):
        super().deliver_report()
        # No actual link. Supply empty adjacent slots, idle return data and
        # the request level. The handlers read and write private RAM only.
        self.cpu.mem_map(SIO, 4096)
        self.store(RX+48, LEVEL)
        self.store(RX+52, EDGE)
        self.store(TX_TABLE+4, EMPTY)
        self.store(TX_TABLE+200, EMPTY)
        self.port_writes = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.observe_port, begin=SIO, end=SIO+4095)
        v.require(not any(self.load(RX+i) for i in (4, 8, 16, 20, 24, 28, 32)), "initial cursors")
        with self.allow(*RECEIVER):
            self.send_abort()
        self.check_link()

    def send_abort(self):
        # In the quiet case there is no external request or clock.
        self.emitted = []
        if self.link_state == "quiet":
            return
        if not self.enabled:
            self.edge()
            v.require(not self.port_writes, "empty transmit")
            return
        self.edge(START)
        for n, word in enumerate(WORDS):
            v.require(self.port_writes == [(OUT, word), (GO, 1)] and self.load(GO) == 1 and
                      self.load(RX+20) == 2*n+2 and not self.load(RX+16)
                      and self.cpu.mem_read(BUFFER+2, 1) == bytes([2]), "serial word")
            self.emitted.append(word)
            if n == 1 and self.link_state == "partial":
                return
            self.store(GO, 0)
            self.store(IN, 0)
            self.port_writes.clear()
            final = n == len(WORDS)-1
            Defaults.call(self, SIO3, (), None, *([END] if final else []))
            v.require(self.port_writes and self.port_writes.pop(0) == (BUSY, 0), "serial clock complete")
        v.require(not self.port_writes and not self.load(GO), "extra clock")
        self.edge()
        v.require(not self.port_writes, "repeat output")

    def check_link(self):
        count, slot = {"quiet": (0, 1), "partial": (2, 2), "complete": (4, 0),
                       "disabled": (0, 0)}[self.link_state]
        done = self.link_state == "complete"
        v.require(tuple(self.emitted) == WORDS[:count] and self.load(RX+16) == done
                  and self.load(RX+20) == (0 if done else 2*count)
                  and self.load(RX+12) == self.enabled and not self.load(RX+8)
                  and self.cpu.mem_read(BUFFER+2, 1) == bytes([slot]), "abort delivery")
        v.require(self.load(SIGNAL) == (0xd0002 if done else 0xc0003*self.enabled)
                  and self.load(0x4530) == 29 and self.cpu.mem_read(POSTER+73, 1) == bytes([2]),
                  "worker or sender changed")


def check_frames(dest):
    names = {f"v52-{heap}-{mode}.png" for heap in ("nested", "fallback") for mode in MODES}
    v.require({p.name for p in dest.iterdir()} == names, "V52 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = 0
    for link in MODES:
        class Probe(Output):
            link_state, enabled = link, link != "disabled"

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            r.check_link()
            menus += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{link}", "v52")
        print("PASS:", link, "16 starts, words emitted", len(r.emitted))
    v.require(menus == 64, "link coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus and suspended workers after local serial checks")
    print("LIMIT: controlled late return, handler entry and clock input. No physical peer or recovery.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
