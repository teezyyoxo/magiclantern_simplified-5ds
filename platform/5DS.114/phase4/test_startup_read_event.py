# SPDX-License-Identifier: GPL-2.0-or-later
"""V57. Follow failed read counts through the first drive worker to FileMgr."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import STOP
from test_startup_decisions import BUFFER, ENTRY
from test_startup_presence import (DEVICE, FLAGS, FM, FM_TASK, LOCK, LOG, LOG1, LOG3, MATCH,
                                   NODE, ROUTE, SEQ, SET, SLOT, STAGE, Presence, bundle,
                                   expected_pixels, stock, v, verify_v33)

READ = [(0xfe2bf174, 0xfe2bf1f4), (0xfe2bf25c, 0xfe2bf276)]
FIRST = [(0xfe2bf276, 0xfe2bf2be), (0xfe2bf2d8, 0xfe2bf2e4)]


class ReadEvent(Presence):
    scenario = "held"
    timing = "early"

    def worker(self, kind):
        v.require(kind == 8 and list(self.mail) == [(8, SLOT)], "pending worker")
        # Use the original first-drive service boundaries through readiness.
        steps = [LOG1, LOG1, LOG1, (0xfe3f4480, (LOCK,), 0),
                 (0xfe31011e, (), 0), LOG1, LOG1, (LOG, (0x22, 3), 0),
                 (0xfe2befd8, (0, DEVICE), 0), (0xfe3de25e, (0xfe74bdcc, 4, 0), 0),
                 (0xfe2bfb7e, (0,), 0), (0xfe3de25e, (0xfe74bdcc, 4, 0), 4),
                 (0xfe3de25e, (0xfe74be1c, 1, 0), 0), (0xfe30fdcc, (3, DEVICE+104), 0),
                 (0xfe30fca4, (3, 0), 0), (0xfe30fe6a, (3, None), 1),
                 (LOG, (0x22, 6), 0), (0xfe2f218a, (DEVICE, NODE, SLOT, 512, 0), 0),
                 (0xfe2f2074, (DEVICE, 0, 0), DEVICE)]
        # Supply the setup fields and only the requested sector result.
        # The pair case assumes a successful preceding sector-zero check.
        self.store(DEVICE, ENTRY)
        self.store(DEVICE+0x28, 512)
        self.store(DEVICE+0x40, 1)
        self.store(DEVICE+0x64, 24)
        pair = self.profile_name == "pair"
        if pair:
            steps.extend([(0xfe2bf276, (DEVICE, 0), 0), (0xfe48b714, (DEVICE+156, None, 65), 0),
                          (0xfe267ebe, (DEVICE, DEVICE+156, 0, 24), 0),
                          (0xfe51640c, (0,), 0), (0xfe2680cc, (0,), 0)])
        steps.extend([(0xfe3f43f0, (1024 if pair else 512,), BUFFER),
                      (ENTRY-1, (DEVICE, BUFFER, 24 if pair else 0, 2 if pair else 1), 0),
                      (LOG, (0x21, 6), 0), (LOG, (0x21, 6), 0), (0xfe3f44c8, (BUFFER,), 0),
                      (LOG, (0x21 if pair else 0x22, 6), 0),
                      (0xfe2bfbdc, (3,), 0), LOG3, (0xfe3f5066, (1,), 0),
                      (0xfe5ab17c, (0x82104001,), 0), (STAGE, (FM_TASK, FM, 6, 1, 1), 0)])
        self.pending = deque(steps)
        self.routing = True
        cpu = self.cpu
        cpu.reg_write(UC_ARM_REG_SP, SLOT+4096)
        with self.allow(*ROUTE, *READ, *([] if pair else FIRST)):
            cpu.emu_start(0xfe28e9b7, STOP, count=40000)
        self.routing = False
        expected = [(0, 1, 0, 8)] + ([(0, 2, 0, 8)] if pair else []) + [(1, 5, 0, 8)]
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == 0xfe28ea40
                  and not self.mail and self.load(DEVICE+0x50) == 1 and self.bridge == expected
                  and self.drive_events == [(1, 15, 1, 0)], "read error route")

    def check_file(self):
        super().check_file()
        v.require(self.remaining == 0x2000 and self.load(SEQ+32) == 0x102000, "pending drive")
        self.worker(8)
        v.require(list(self.file_queue) == [(FM, 6, 1, 1)], "drive packet")
        self.in_file = True
        self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, LOG3, (LOG, (0x24, 5), 0),
                  (0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3,
                  *((SET, (key, None, 4), 0) for key in
                    (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015)),
                  *MATCH, (0xfe3fb3f6, (), 0), limit=5000)
        self.in_file = False
        self.remaining = self.load(SEQ+32) & 0x2000
        v.require(self.writes[1] == (0x80000020, 2) and self.completions[-1] == (0xfe31eb4f, 0x2000)
                  and self.load(SEQ+32) == 0x100000 and not self.file_queue, "read error completion")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = 0
    for label in ("first", "pair"):
        class Probe(ReadEvent):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            runs += 1
        print("PASS:", label, "16 starts, drive bridge", r.bridge, "error event", r.drive_events)
    v.require(runs == 32, "read event coverage")
    print("PASS: 32 verified menus, 32 FileMgr errors and 32 completions of 0x2000")
    print("LIMIT: supplied setup, count zero, service results and first-drive presence.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
