# SPDX-License-Identifier: GPL-2.0-or-later
"""V49. Check which sequencer and which stage each 0x80 completion reaches."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1

from test_services import Replay
from test_startup_clients import MISS
from test_startup_defaults import (COMPLETE, FLAGS, FM, FM_TASK, LOG, LOG3, MATCH, PNG, Q, SEQ, SET,
                                   STAGE, Defaults, Measured, bundle, expected_pixels, neutral,
                                   snapshot, stock, v, verify_v33)
from test_startup_queue import CREATE, POST

# Bound unrelated services in the third follow-up handler. Keep both FileMgr
# and the helper signaling 0x4000 in the same startup sequence.
SERVICES = (0xfe253030, SET, 0xfe46605c, LOG, 0xfe461f58, 0xfe25493c, 0xfe254b92, 0xfe254bc4,
            0xfe254d70, 0xfe46c376, 0xfe3adea4, 0xfe12a1c8, 0xfe12afda, 0xfe12a584, 0xfe0fae86,
            0xfe0faefa, 0xfe50c994, 0xfe2b0250, 0xfe0fa8fa, 0xfe2b04d2, 0xfe2b04a6, 0xfe2b0730,
            0xfe2b04d2, 0xfe2b04a6, 0xfe594696, 0xfe59488e, 0xfe5948b6, 0xfe5948de, 0xfe12a850,
            0xfe12a28a, 0xfe12b0a2, 0xfe12a646, 0xfe254da2, 0xfe1fea7e, 0xfe255e8a,
            0xfe54bcd2, 0xfe0f1610, 0xfe4ed8fa, 0xfe4ec9b4, 0xfe5933de, 0xfe12ba96, 0xfe17e660,
            0xfe0f481e, 0xfe0f45ee, 0xfe0f427e, 0xfe12c054, 0xfe0f5832)
CASES = (("early", "early", 0), ("middle", "between", 0),
         ("drive", "early", 0), ("drive-middle", "between", 0),
         ("timer", "late", 0x80), ("media", "late", 0x80))
ALT, INBOX = 0x350000, 0x188
PACKET = (FM, 3, COMPLETE, 0x80)


class Later(Defaults):
    scenario = "early"
    alternate = False

    def advance(self, index, services):
        if index == 3:
            v.require(self.posts == [3] and not self.load(SEQ+32) and not self.file_queue, "stage three")
            self.code.extend([(0xfe0f0f42, 0xfe0f11ae), (0xfe0f0b90, 0xfe0f0c60),
                              (0xfe5a8058, 0xfe5a8082), (0xfe31eb56, 0xfe31ec1a),
                              (0xfe31c44c, 0xfe31c47a)])
            for page in (0xd209f000, 0xd20b0000):
                if not any(lo <= page <= hi for lo, hi, _ in self.cpu.mem_regions()):
                    self.cpu.mem_map(page, 4096)
            self.code = [(a, b) for a, b in self.code if not any(a <= pc < b for pc in SERVICES)]
            services = [(pc, (), 0) for pc in SERVICES]
            services.append((STAGE, (FM_TASK, *PACKET), 0))
            if not self.load(0x4554):
                services.extend((pc, (), 0) for pc in
                                (LOG, 0xfe310c78, 0xfe4c4086, 0xfe0f5a10, 0xfe418644, 0xfe416e5c,
                                 0xfe5dee48, 0xfe0fc88e, 0xfe5dff96, 0xfe41763a, 0xfe0f5ee4))
            services.extend([*MATCH, (0xfe0f6fb0, (0x1f00000, 0x100000, 0x1e00000, 0x100000), 0)])
        super().advance(index, services)

    def signal(self, mask):
        if mask != 0x4080:
            try:
                return super().signal(mask)
            except Measured:
                v.require(mask == 0x100000 and self.sent == [0, 1] and not self.file_queue, "late wait")
                self.other_sequence()
                raise
        v.require(self.load(SEQ+32) == 0x80 and self.load(SEQ+28) == 4 and not self.posts
                  and list(self.file_queue) == [PACKET] and self.load(self.file+28) == 2, "later wait")
        steps = [LOG3]
        if self.load(FM+0x134):
            steps.append((SET, (0x80060000, FM+0x160, 4), 0))
        steps.extend([(0xfe5ae67c, (14, None, FM+0x8c), 0), (0xfe49347a, (), 0),
                      (0xfe31ee00, (FM,), 0), *MATCH])
        self.in_file = True
        self.call(0xfe5a7dc7, self.file_queue.popleft(), self.file, *steps)
        self.in_file = False
        v.require(self.load(self.file+28) == 3 and self.completions[-1] == (0xfe31ec17, 0x80)
                  and self.load(FM+64) == 0x80 and not self.load(SEQ+32)
                  and self.posts == [4], "message three completion")

    def step(self, cpu, pc, size, data):
        if pc == 0xfe5a8058:
            v.require(self.load(SEQ+28) == 4 and self.load(SEQ+32) == 0x4080, "wrong stage")
        if self.alternate:
            if pc in (CREATE, POST):
                return Replay.step(self, cpu, pc, size, data)
            if pc in (0xfe0fcf60, 0xfe0fd066):
                return
            if pc == 0xfe0fcff6:
                v.require(cpu.reg_read(UC_ARM_REG_R0) == ALT and cpu.reg_read(UC_ARM_REG_R1) == 0x80,
                          "alternate signal")
        super().step(cpu, pc, size, data)

    def other_sequence(self):
        self.alternate = True
        self.seq = ALT
        self.cpu.mem_map(ALT, 4096)
        self.code.append((0xfe0f2a80, 0xfe0f2b42))
        title = self.load(0xfe742870)
        # Enter the abort handler directly, bypassing the earlier fixture's
        # property delivery. Model its queue separately from the startup queue.
        Replay.call(self, 0xfe0f2aa7, (0,), 1, (LOG, (0x8c, 22), 0), (LOG, (0, 3), 0),
                    (0xfe3f4510, (36,), ALT), (CREATE, (title, 10), INBOX),
                    (0xfe3f4478, (title, 17, 4096, 0xfe0fce89, ALT), 0x18a),
                    (0xfe52a4cc, (0x8c,), 0), (0xfe5a8286, (17, 1, 0xfe0f2a9d, 0x80), 0),
                    (0xfe46d90c, (400, 0xfe0f2a81, 0xfe0f2a81, 0), 0))
        v.require(self.load(0x4910) == ALT and self.load(0x492c) == self.load(ALT+32) == 0x80
                  and self.load(0x4520) == SEQ, "sequence ownership")
        for index, timer in enumerate((self.scenario == "timer", self.scenario != "timer")):
            steps = MISS.copy() if index else [*MATCH, (POST, (INBOX, 0), 0)]
            if timer:
                self.call(0xfe0f2a81, (), 0, *steps, (0xfe3f3e0c, (0x8c, 22, None, 0x80), 0))
            else:
                self.call(0xfe0f2a9d, (0x80,), 3 if index else 0, *steps)
            v.require(not self.load(ALT+32) and self.load(SEQ+32) == 0x80 and self.load(SEQ+28) == 2
                      and not self.posts and self.load(Q+16) == 10, "wrong sequence released")


def check_frames(dest):
    names = {f"v49-{heap}-{name}.png" for heap in ("nested", "fallback")
             for name, _, pending in CASES if not pending}
    v.require({p.name for p in dest.iterdir()} == names, "V49 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = {0: 0, 0x80: 0}
    for name, when, pending in CASES:
        class Probe(Later):
            scenario, timing = name, when
            mode = "released" if name.startswith("drive") else "normal"

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(pending and r.load(SEQ+32) == pending, "wrong remaining bits")
            else:
                v.require(not pending, "missing stage-one wait")
                r.finish_start(pixels)
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{name}", "v49")
            counts[pending] += 1
        print("PASS:", name, "16 starts, pending", hex(pending))
    if dest:
        check_frames(dest)
    v.require(counts == {0: 64, 0x80: 32}, "stage coverage")
    print("PASS: 96 starts, 64 verified menus after message three, 32 pending the earlier 0x80")
    print("LIMIT: supplied service results, event order, separate abort queue and callback timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
