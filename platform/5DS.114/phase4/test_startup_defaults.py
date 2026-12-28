# SPDX-License-Identifier: GPL-2.0-or-later
"""V45. Replay FileMgr defaults and the prepare readiness decision."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

from test_startup_barrier import (Barrier, COMPLETE, FLAGS, LOG, MATCH, PM, PNG, Q, SEQ, STAGE,
                                  bundle, expected_pixels, neutral, snapshot, stock, v, verify_v33)
from test_startup_clients import FM, FM_TASK, KEY, Measured

SYNC = 0x2070004
TAKE = (0xfe3f44e0, (0x156, 0), 0)
GIVE = (0xfe3f4480, (0x156,), 0)
SET = 0xfe465ce2
VALUE = PM+0x900
DRIVE = 0xfe5adaf5
LOG3 = (LOG, (0x24, 3), 0)

# Scenario, registration timing, expected bits after the last stage-one event.
CASES = (("normal", "early", 0), ("middle", "between", 0), ("late", "late", 0x80),
         ("limit", "early", 0), ("repeat", "early", 0),
         ("corrected", "early", 0), ("deferred", "early", 0x80),
         ("waiting", "early", 0x2000), ("released", "early", 0),
         ("waiting-late", "late", 0x2080), ("released-late", "late", 0x80))


class Defaults(Barrier):
    mode = "normal"

    def initial_messages(self):
        super().initial_messages()
        self.defaults, self.writes, self.decisions = [], [], []
        self.present = self.mode.startswith(("waiting", "released"))
        self.release = self.mode.startswith("released")
        self.correct = self.mode in ("corrected", "deferred")
        self.code.extend([(0xfe31d786, 0xfe31da24), (0xfe31c67a, 0xfe31c7aa),
                          (0xfe31c80c, 0xfe31c810), (0xfe31c940, 0xfe31c944),
                          (0xfe5adaf4, 0xfe5adb44), (0xfe5addc0, 0xfe5adec4),
                          (0xfe31eada, 0xfe31eb56), (0xfe31c47a, 0xfe31c574)])

    def step(self, cpu, pc, size, data):
        if pc == 0xfe5a7d28:
            key = cpu.reg_read(UC_ARM_REG_R0)
            if cpu.reg_read(UC_ARM_REG_R2) == VALUE+16:
                return  # separately scheduled redelivery
            addr, args, _ = self.pending.popleft()
            v.require(addr == pc and args == (key, FM, VALUE, 4), "file default")
            self.defaults.append(key)
            if key == SYNC:
                self.pending.extendleft(reversed([LOG3, (0xfe46ebce, (FM+0x70, VALUE), 0)]))
            else:
                self.pending.appendleft((STAGE, (FM_TASK, FM, 1, key, VALUE), 0))
            return
        if getattr(self, "in_file", False):
            if pc == SET:
                self.writes.append((cpu.reg_read(UC_ARM_REG_R0), self.load(cpu.reg_read(UC_ARM_REG_R1))))
            if pc in (0xfe31eaa8, 0xfe31eb32):
                self.decisions.append((pc, cpu.reg_read(UC_ARM_REG_R0), self.load(FM+64)))
        super().step(cpu, pc, size, data)

    def previous_clients(self):
        # Append the extra message at the same pause as the defaults. In
        # the deferred case the harness delivers it only after prepare.
        if self.nodes:
            return
        super().previous_clients()
        self.drained = []
        if self.mode == "corrected":
            # Registration of the power client normally enables this
            # acknowledgement helper later in the V34 fixture.
            self.code.append((0xfe4661f4, 0xfe466226))
            self.drained = list(self.file_queue)
            while self.file_queue:
                self.dispatch_file()
        if self.mode in ("corrected", "repeat"):
            self.redeliver()

    def redeliver(self):
        if self.correct:
            v.require(self.writes[0] == (KEY, 0), "missing zero correction request")
        self.store(VALUE+16, 0)
        self.call(0xfe5a7d29, (KEY, FM, VALUE+16, 4), None,
                  (STAGE, (FM_TASK, FM, 1, KEY, VALUE+16), 0))

    def dispatch_file(self):
        args = self.file_queue.popleft()
        _, kind, key, ptr = args
        state, slot = self.load(self.file+28), self.load(FM+64)
        if kind == 1:
            level = 2 if 0x2010006 <= key <= 0x201000b or 0x2010010 <= key <= 0x2010012 else 3
            steps = [TAKE, (LOG, (0x24, level), 0)]
            if key == 0x205001d:
                steps.append(LOG3)
            if key == KEY:
                # V34 supplies a shared scratch word. Vary only this
                # handler's value, restoring it before the next read.
                if ptr == VALUE:
                    self.store(ptr, 10000 if self.correct else 9999 if self.mode == "limit" else 0)
                if self.load(ptr) > 9999:
                    steps.extend([(LOG, (0x24, 6), 0), (SET, (KEY, FM+0x6c, 4), 0)])
                elif not state and slot:
                    steps.extend(MATCH)
                    slot = 0
            steps.append(GIVE)
        elif kind == 0:
            steps = [LOG3, (0xfe4662b6, (5,), 1), (LOG, (0x24, 6), 0), (0xfe3f4aea, (None, None), 0)]
        elif kind == 2:
            steps = [LOG3, (0xfe46e86a, (0x24, 28, DRIVE), 0), (0xfe5ae610, (FM+0x88,), 0)]
            if self.present:
                steps.append((0xfe46e8d8, (1, 0, 0), 0))
            else:
                steps.extend([LOG3, (SET, (0x80000020, None, 4), 0)])
            steps.extend([LOG3, (SET, (0x80000021, None, 4), 0)])
            if not self.present:
                steps.extend([(LOG, (0x24, 5), 0), *MATCH])
            state, slot = (1 if self.present else 2), 0x2000
        else:
            v.require(args == (FM, 6, 0, 1) and state == 1, "unexpected drive event")
            steps = [LOG3, (0xfe3fb3d8, (), 0), (0xfe31dd30, (FM, 1), 0), LOG3]
            steps.extend((SET, (prop, None, 4), 0) for prop in
                         (0x80000020, 0x2010006, 0x2010000, 0x2010010, 0x2010015))
            steps.extend([*MATCH, (0xfe3fb3f6, (), 0)])
            state = 2
        self.in_file = True
        self.call(0xfe5a7dc7, args, self.file, *steps, limit=5000)
        self.in_file = False
        if kind == 1 and key == KEY:
            v.require(self.load(FM+0x6c) == (9999 if self.mode == "limit" else 0), "file count")
            self.store(VALUE, 0)
        v.require(self.load(self.file+28) == state and self.load(FM+64) == slot
                  and self.load(FM+60) == (COMPLETE if slot else 0), "file callback or state")
        self.file_history.append((kind, state, slot, self.load(SEQ+32)))

    def check_file(self):
        keys = [self.load(0xfe745478+4*i) for i in range(37)]
        queued = [k for k in self.defaults if k != SYNC]
        v.require(self.defaults == [k for k in keys if k < 0x80000000] and len(self.defaults) == 23
                  and len(queued) == 22 and queued[17] == KEY, "default coverage")
        expected = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        pos = {"early": 0, "between": 1, "late": 2}[self.timing]
        expected[pos:pos] = [(FM, 1, k, VALUE) for k in queued]
        if self.mode in ("corrected", "repeat"):
            expected.insert(22, (FM, 1, KEY, VALUE+16))
        v.require(self.drained + list(self.file_queue) == expected and self.load(FM+8) == self.file
                  and self.load(FM+64) == 0x80
                  and not self.load(self.file+28), "initial file order")
        v.require([self.load(FM+0xc8+i*0x6c) for i in range(3)] == [1, 1, 0]
                  and not any(self.load(FM+x+i*0x6c) for x in (0xcc, 0xd0, 0xec) for i in range(3)),
                  "initial drive flags")
        if self.present:
            # Supply a presence update through the callback before draining.
            self.call(DRIVE, (0, 1, 1, 0), None, LOG3)
            v.require(self.load(FM+0xcc) == 1, "drive absent")
        while self.file_queue:
            self.dispatch_file()
        if self.mode == "deferred":
            self.redeliver()
            self.dispatch_file()
        late = self.timing == "late" or self.mode == "deferred"
        calls = [] if late else [(0xfe31d1c7, 0x80)]
        writes = [(KEY, 0)] if self.correct else []
        decisions = [(0xfe31eaa8, int(not self.present), 0x2000)]
        if not self.present:
            calls.append((0xfe31eac9, 0x2000))
            writes.append((0x80000020, 0))
        writes.append((0x80000021, 0))
        if self.release:
            v.require(self.completions == calls and not self.load(FM+0xd0), "early completion")
            self.call(DRIVE, (0, 15, 1, 0), None, LOG3, (STAGE, (FM_TASK, FM, 6, 0, 1), 0))
            self.dispatch_file()
            v.require(self.load(FM+0xd0) == 1, "drive state")
            decisions.append((0xfe31eb32, 1, 0x2000))
            calls.append((0xfe31eb4f, 0x2000))
            writes.extend([(0x80000020, 1), (0x2010006, 0), (0x2010000, 0), (0x2010010, 0), (0x2010015, 0)])
        self.remaining = (0x80 if late else 0) | (0x2000 if self.present and not self.release else 0)
        v.require(self.completions == calls and self.decisions == decisions and self.writes == writes
                  and not self.file_queue and self.load(SEQ+32) == 0x100000 | self.remaining, "file results")

    def signal(self, mask):
        if mask == 0x100000 and self.remaining:
            self.rendezvous()
            v.require(self.load(SEQ+32) == self.remaining and not self.posts and self.load(Q+16) == 10,
                      "wrong stage-one wait")
            raise Measured
        super().signal(mask)


def check_frames(dest):
    names = {f"v45-{heap}-{name}.png" for heap in ("nested", "fallback")
             for name, _, pending in CASES if not pending}
    v.require({p.name for p in dest.iterdir()} == names, "V45 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = {0: 0, 0x80: 0, 0x2000: 0, 0x2080: 0}
    for name, when, pending in CASES:
        class Probe(Defaults):
            mode, timing = name, when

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
                    snapshot(r, pixels, dest, f"{heap}-{name}", "v45")
            counts[pending] += 1
        print("PASS:", name, "16 starts, pending", hex(pending))
    if dest:
        check_frames(dest)
    v.require(counts == {0: 96, 0x80: 48, 0x2000: 16, 0x2080: 16}, "file coverage")
    print("PASS: 176 starts, 96 final menus, 48 pending 0x80, 16 pending 0x2000, 16 pending 0x2080")
    print("LIMIT: supplied values, service results, callback inputs and schedules. No physical drive.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
