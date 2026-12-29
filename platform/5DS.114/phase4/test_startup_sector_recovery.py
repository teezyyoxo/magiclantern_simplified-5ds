# SPDX-License-Identifier: GPL-2.0-or-later
"""V57. Follow sector recovery through drive start, reset, identification and retry."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_LR

from test_services import REGS, Replay
from test_startup_decisions import (BUFFER, CODE, CONTEXT, ENTRY, FLAGS, LOCK, LOG, PNG, ROW,
                                    SHORT, Sequence, bundle, expected_pixels, neutral,
                                    snapshot, stock, v, verify_v33)
from test_startup_drive_retry import ENABLED, PORT

IDENT, CARD, DEVICE = 0x67f30, 0x6e6a8, CONTEXT
READER, RELATIVE, SETUP = 0xfe2bf175, 0xfe2bf1a3, 0xfe2f2075
STATUS, DATA, WRITE = 0xfe74bfac, 0xfe74bfd4, 0xfe74bfc0
READY, START, END = 0xfe2e357a, 0xfe2bfb7e, 0xfe2bfbdc
NATIVE = [*CODE, (0xfe2bf174, 0xfe2bf1ac), (START, 0xfe2bfc0c),
          (0xfe2bfc0e, 0xfe2bfc74), (READY, 0xfe2e35e0), (0xfe2f1592, 0xfe2f164c),
          (0xfe2f0fb2, 0xfe2f1264), (0xfe2f12c4, 0xfe2f158a), (0xfe2f158e, 0xfe2f1592),
          (0xfe2f227a, 0xfe2f22a2), (0xfe31011e, 0xfe31024c), (0xfe2f2074, 0xfe2f218a),
          (0xfe28f0fc, 0xfe28f118)]
# Synthetic identify words. The geometry, feature and speed fields are
# selected for the replay. They describe no physical card.
WORDS = {1: 7, 3: 6, 6: 9, 7: 2, 8: 3, 83: 0x400, 164: 0x8040}


class Media(Sequence):
    tracing_media = False

    def sequence(self):
        self.case = self.profile_name
        self.profile_name = "ready"
        super().sequence()
        cpu = self.cpu
        saved, code = cpu.context_save(), self.code
        # Restore all fixture data before resuming the outer startup test.
        regions = [(DEVICE, 192), (CARD, 128), (IDENT, 512), (ENABLED, 4),
                   (PORT, 4), (0x13444, 4), (0, 16)]
        allocated = []
        for address, length in regions:
            for page in range(address & ~4095, address+length, 4096):
                if not any(a <= page <= b for a, b, _ in cpu.mem_regions()):
                    cpu.mem_map(page, 4096)
                    allocated.append(page)
        original = [(a, bytes(cpu.mem_read(a, n))) for a, n in regions]
        self.status_checks, self.row_args, self.returns = [], [], []
        self.drive_polls = self.ident_words = self.start_calls = self.stop_calls = 0
        self.stages, self.status_waits, self.guard = [], [], []
        self.commands = []
        self.profile = "ready"
        # Recovery supplies zero as the geometry output base. Model the
        # low RAM separately from the outer replay's executable page.
        permissions = next(p for a, b, p in cpu.mem_regions() if a == 0)
        cpu.mem_protect(0, 4096, UC_PROT_READ | UC_PROT_WRITE)
        self.tracing_media = True
        try:
            self.code = NATIVE
            cpu.mem_write(CARD, bytes(128))
            cpu.mem_write(DEVICE, bytes(192))
            self.store(ENABLED, 1)
            self.store(DEVICE, ENTRY)
            self.store(DEVICE+0x40, 1)
            self.store(DEVICE+0x44, LOCK-2)
            self.store(DEVICE+0x48, LOCK)
            self.store(DEVICE+0x7c, 3)
            self.run_case()
        finally:
            self.code = code
            self.tracing_media = False
            for addr, payload in original:
                cpu.mem_write(addr, payload)
            cpu.mem_protect(0, 4096, permissions)
            for page in allocated:
                cpu.mem_unmap(page, 4096)
            cpu.context_restore(saved)

    def short_result(self, command, reg, value):
        self.commands.append((command, reg, value))
        if (command, reg) == (0xfe74bdcc, 4):
            if self.caller == 0xfe2e3586:
                return int(self.profile == "absent")
            self.drive_polls += 1
            return 0 if self.profile == "unready" else 4
        if (command, reg) == (STATUS, 0x1f7):
            return 0x50
        if (command, reg) == (STATUS, 7):
            return int(self.caller == 0xfe2f12ce and self.profile == "status")
        if command == DATA:
            n = self.ident_words
            self.ident_words += 1
            return WORDS.get(n % 256, 0)
        return 0

    def step(self, cpu, pc, size, data):
        if not self.tracing_media:
            return super().step(cpu, pc, size, data)
        self.caller = cpu.reg_read(UC_ARM_REG_LR) & ~1
        if pc in (0xfe2f15f0, READY, 0xfe2f1592, 0xfe2f11e0, 0xfe2f0fb2):
            self.stages.append(pc)
        if pc == START:
            self.start_calls += 1
        if pc == END:
            self.stop_calls += 1
        if pc == 0xfe2f19c6:
            self.returns.append(cpu.reg_read(REGS[0]))
        if pc == 0xfe2bfc0e:
            if self.caller == 0xfe2f15c0 and self.profile == "reset":
                self.store(ENABLED, 0)  # Supply a stopped device at the first reset poll.
            self.status_checks.append(cpu.reg_read(REGS[1]))
        if pc == LOG:
            self.pending.append((pc, (), 0))
        elif pc == SHORT:
            self.pending.append((pc, (None, None, None), self.short_result))
        elif pc == ROW:
            self.row_args.append(tuple(cpu.reg_read(r) for r in REGS))
            self.pending.append((pc, (), self.outcomes.pop(0)))
        elif pc in (0xfe2f0e5a, 0xfe2f0f20):
            self.pending.append((pc, (), 0))
        elif pc in (0xfe2bfb40, 0xfe2bfb5c):
            self.pending.append((pc, (0,), 0))
        elif pc in (0xfe3f44e0, 0xfe3f4480):
            self.guard.append(pc)
            self.pending.append((pc, (LOCK, 2000) if pc == 0xfe3f44e0 else (LOCK,), 0))
        elif pc == 0xfe307548:
            self.status_waits.append(cpu.reg_read(REGS[0]))
            self.pending.append((pc, (), 0))
        elif pc == 0xfe3f4500:
            self.pending.append((pc, (10,), 0))
        elif pc == 0xfe5967b0:
            self.pending.append((pc, (None, CARD+0x37, 5), 1))
        Replay.step(self, cpu, pc, size, data)


CAPTURES = ("ready", "absent", "unready", "status")
# Reached stages, starts, stops, readiness polls, long status polls.
CASES = {"ready": (5, 1, 0, 1, 5), "absent": (2, 0, 0, 0, 0),
         "unready": (2, 3, 3, 1500, 0), "reset": (3, 1, 0, 1, 1),
         "status": (4, 1, 0, 1, 3)}
STAGES = [0xfe2f15f0, READY, 0xfe2f1592, 0xfe2f11e0, 0xfe2f0fb2]


class RecoveryPath(Media):
    def run_case(self):
        self.profile = self.case
        depth, starts, stops, polls, long = CASES[self.case]
        ready = self.case == "ready"
        blocked = self.case in ("unready", "reset")
        self.outcomes = [1]*3 + ([] if blocked else [0])
        self.store(DEVICE+0x8c, 0x10032)
        Replay.call(self, READER, (DEVICE, BUFFER, 1, 12), int(blocked), limit=100000)
        v.require(self.stages == STAGES[:depth] and self.returns == [int(not ready)]
                  and (self.start_calls, self.stop_calls, self.drive_polls) == (starts, stops, polls)
                  and self.load(ENABLED) == int(not blocked), "drive recovery")
        v.require(self.status_checks == [100]*3 + [5000]*long + [100]*(3 if blocked else 1)
                  and self.status_waits == [1, 50, 30]*starts + [10, 10]*int(depth >= 3),
                  "recovery polls")
        writes = [(r, n) for cmd, r, n in self.commands if cmd == WRITE]
        expected = [(14, 6), (14, 2)] if depth >= 3 else []
        if depth >= 4:
            expected += [(14, 0), (14, 0)] + [(i, 0) for i in range(1, 7)] + [(7, 236)]
        if ready:
            expected += [(2, 100), (7, 227), (2, 65), (1, 3), (7, 239)]
            v.require([self.load(i) for i in range(0, 16, 4)] == [7, 6, 9, 0x20003],
                      "geometry output")
        v.require(writes == expected and self.ident_words == 256*int(ready)
                  and self.commands.count((0xfe74bf98, 50, 0x41)) == int(depth >= 3),
                  "reset and identify")
        v.require(self.guard == [0xfe3f44e0, 0xfe3f4480] and not self.outcomes
                  and self.row_args == [(BUFFER, 512, 1, 4)]*(3 if blocked else 4)
                  and self.load(DEVICE+0x54) == int(blocked), "retry after helper")
        if ready:
            v.require(self.load(DEVICE+0x90) == self.load(DEVICE+0x94) == 1, "mode fields")
            self.outcomes = [0]
            Replay.call(self, READER, (DEVICE, BUFFER, 1, 13), 0)
            v.require(self.row_args[4:] == [(BUFFER, 512, 1, 6)], "new read mode")


def check_frames(dest):
    names = {f"v57-{heap}-{label}.png" for heap in ("nested", "fallback") for label in CAPTURES}
    v.require({p.name for p in dest.iterdir()} == names, "V57 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    menus = requests = words = 0
    for label in CASES:
        class Probe(RecoveryPath):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            requests += len(r.row_args)
            words += r.ident_words
            r.finish_start(pixels)
            menus += 1
            if dest and not thumb and ten and kind == 14 and label in CAPTURES:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v57")
        print("PASS:", label, "16 starts, helper return", r.returns[0],
              "poll limits", r.status_checks, "rows", len(r.row_args))
    v.require((menus, requests, words) == (80, 304, 4096), "recovery coverage")
    if dest:
        check_frames(dest)
    print("PASS: 80 verified menus, 80 recovery calls, 304 rows and 4096 identify words")
    print("LIMIT: modeled low RAM, register replies, waits, locks, comparison, row setup and results.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
