# SPDX-License-Identifier: GPL-2.0-or-later
"""V64. Deliver all 26 fields of a group-two item-13 report to the startup subscriptions."""
from collections import deque
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R7,
                               UC_ARM_REG_SP)

from test_startup_delivery import STATE
from test_startup_owners import TABLE as THREE
from test_startup_publish_drive import (ALLOC, BODY, COPY, COPY_BLOCK, CURRENT, FILE_THREAD,
                                         FLAGS, FM, FM_ENTRY, FM_TASK, FQUEUE, GIVE, LISTEN, LOG,
                                         OWNER, PM_TASK, PNG, PQUEUE, PROFILES, REGS, SENDER, SLOTS,
                                         STACK, TABLE, TAKE, THREAD, Publisher, Replay, bundle,
                                         expected_pixels, neutral, snapshot, stock, v, verify_v33, words)

SPACE, DYNAMIC, HEAD = 0x380000, 0xfe746420, 0xa364
# Descriptor order. Negative numbers select rows of the separate 13-entry list.
ROWS = (121, 23, 24, 25, 105, 106, 107, 26, 20, 21, 30, -9, -10, -12, -11,
        5, 6, 7, 53, 69, 68, 75, 80, 81, 145, 146)
ITEMS = (51, 32, 33, 34, 35, 36, 37, 55, 46, 44, 61, 66, 67, 70, 68,
         12, 13, 14, 66, 126, 124, 137, 142, 144, 145, 156)
KEYS = (0x80000029, 0x8000001d, 0x8000001e, 0x8000001f, 0x80000020, 0x80000021,
        0x80000022, 0x80040001, 0x8000002a, 0x80040002, 0x8004000f, 0x80040016,
        0x80040017, 0x8004001b, 0x80040018, 0x8003000b, 0x8003000c, 0x8003000d,
        0x80030042, 0x80040043, 0x80040041, 0x8004004c, 0x80040051, 0x80040052,
        0x80040054, 0x8004005b)
FILES = (1, 2, 3, 4, 5, 6, 7, 9, 15, 16, 17)
DATA = (bytes.fromhex("010203 010101 0001 0002 0003 00 01 02")+bytes(range(15, 20))
        +bytes((1, 1, 1))+bytes(range(23, 39)))
VALUES = (0x030201, 1, 1, 1, 1, 2, 3, 0, 1, 2, 15, 16, 17, 18, 19, 1, 1, 1,
          bytes(range(23, 30)), 30, 31, 32, 33, 34, 0x2423, 0x2625)
CODE = [(0xfe46eb6e, 0xfe46eb72), (0xfe51675c, 0xfe516776), (0xfe2680fc, 0xfe268108),
        (0xfe0f0590, 0xfe0f08dc), (0xfe31c944, 0xfe31cba0), (0xfe2e140e, 0xfe2e143c),
        (0xfe0fe40e, 0xfe0fe42a), (0xfe3f43c0, 0xfe3f43c4), (0x8000af74, 0x8000af98)]


class Whole(Publisher):
    decoding = False

    def step(self, cpu, pc, size, data):
        if self.decoding:
            if pc == 0xfe2e1350:
                self.lookups.append((cpu.reg_read(REGS[3]), self.load(cpu.reg_read(UC_ARM_REG_SP))))
                return  # Execute the resolver for every descriptor, including the linked list.
            if pc == 0xfe34d820:
                self.updates.append(cpu.reg_read(REGS[1]))
            if pc == FM_ENTRY-1:
                self.depths.append(self.load(FQUEUE+16) >> 16)
        super().step(cpu, pc, size, data)

    def setup_fields(self):
        self.setup_reports()
        self.cpu.mem_map(SPACE, 8192)
        self.copy(0xa1d0, 0xfeeb08f0, 8)
        self.code.extend(CODE)
        self.store(0xa350, SPACE)
        self.store(0xa348, SPACE+1024)
        self.store(HEAD, HEAD)
        self.store(HEAD+4, HEAD)
        self.records = []
        # Keep V63's installed drive owner. For the other inputs call the
        # common record constructor with supplied storage and no output callbacks.
        for i, (n, item, key) in enumerate(zip(ROWS, ITEMS, KEYS)):
            three = 15 <= i <= 18
            row = DYNAMIC-12*n if n < 0 else (THREE if three else TABLE)+16*n
            group = 3 if three else 1
            v.require(self.cpu.mem_read(row, 12) == words(group, item, key), "owner table")
            old = self.nodes.get(key)
            rec = self.load(old[0][0]+4)-28 if old else SPACE+4096+36*i
            length = {121: 3, 145: 2, 146: 2, 53: 7}.get(n, 4)
            owner = OWNER
            if n != 23:
                owner = SPACE+2048+24*i
                steps = [] if old else [(ALLOC, (36,), rec)]
                if length == 7:
                    steps.append((ALLOC, (7,), SPACE+6000))
                ptr = SPACE+6100 if n < 0 else row+12
                dest = SPACE+6000 if length == 7 else rec+4
                steps.extend([(COPY, (dest, ptr, length), self.copy), (ALLOC, (24,), owner)])
                self.cpu.mem_write(STACK+4, bytes(8))
                Replay.call(self, 0xfe350a5b, (key, ptr, length, 0, 0), owner, *steps, limit=4000)
            v.require(self.load(rec) == key and self.load(rec+24) == owner
                      and self.load(rec+8) == length and self.load(owner) == key, "owner binding")
            self.records.append(rec)
            if n < 0:
                self.store(SPACE+6200-4*n, owner)
            else:
                self.store(SPACE+1024*three+4*n, owner)
        self.link_extra()

    def link_extra(self):
        # Execute just the last four inserts. Rows 11 and 12 are visited in
        # the opposite order when the report is subsequently decoded.
        cpu = self.cpu
        saved = cpu.context_save()
        self.pending = deque((ALLOC, (20,), SPACE+6400+20*i) for i in range(4))
        cpu.reg_write(UC_ARM_REG_SP, STACK-64)
        cpu.reg_write(UC_ARM_REG_R4, 9)
        cpu.reg_write(UC_ARM_REG_R5, DYNAMIC)
        cpu.reg_write(UC_ARM_REG_R7, SPACE+6200)
        cpu.emu_start(0xfe0fe40f, 0xfe0fe42a, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fe42a and not self.pending, "list inserts")
        cpu.context_restore(saved)
        node = self.load(HEAD+4)
        for item in (70, 68, 67, 66):
            v.require(self.load(node+8) == 1 and self.load(node+12) == item, "list entry")
            node = self.load(node+4)
        v.require(node == HEAD, "list closure")

    def field_services(self):
        yield COPY_BLOCK, (None, 0xfe9fb7f8, 312), self.copy
        for i in (1, 2):
            yield LOG, (0x24, 22, None, KEYS[i]), 0
        yield COPY, (SPACE+6000, BODY+23, 7), self.copy
        yield LOG, (0x8b, 3), 0
        for _ in range(2):
            yield LOG, (1, 3), 0
        for i in FILES:
            yield TAKE
            yield LOG, (0x24, 2 if i in (1, 2, 15, 16) else 3), 0
            if i == 9:
                yield 0xfe3fb3d8, (), 0
                yield LOG, (0x24, 5), 0
                yield 0xfe3fb3f6, (), 0
            yield GIVE

    def check_fields(self):
        expected = [(3 if 15 <= i <= 18 else 1, item) for i, item in enumerate(ITEMS)]
        v.require(self.lookups == expected and self.updates == list(KEYS)
                  and self.walks == [(key, 0, 7 if i == 18 else 4) for i, key in enumerate(KEYS)],
                  "complete unflagged walk")
        for rec, value in zip(self.records, VALUES):
            if isinstance(value, bytes):
                v.require(self.cpu.mem_read(self.load(rec+4), 7) == value, "seven-byte field")
            else:
                v.require(self.load(rec+4) == value, "numeric field")
        pm = self.manager_addr
        packet = self.buffer+40
        sent = [(PM_TASK, pm, 10, packet, 20)]
        sent.extend((FM_TASK, FM, 1, KEYS[i], self.records[i]+4) for i in FILES)
        v.require(self.cpu.mem_read(packet, 20) == words(2, 13, BODY, 40, self.trailer)
                  and self.sent == sent and self.arrivals == [a[1:] for a in sent]
                  and self.freed == [SLOTS+16*i for i in range(12)], "report and file dispatch")
        v.require(self.turns == [THREAD, FILE_THREAD, SENDER] and self.depths == list(range(10, -1, -1))
                  and self.load(CURRENT) == SENDER and self.load(PQUEUE) == THREAD
                  and self.load(FQUEUE) == FILE_THREAD and self.load(FQUEUE+16) == 2000
                  and not self.load(pm+24) and self.load(pm+28) == 0xffffffff
                  and not self.active and not self.load(0xa29c), "queue and acknowledgment state")
        v.require(self.load(0x4534) == 31 and self.load(FM+0x60) == 2
                  and self.load(0x491c) == self.load(FM+204) == self.load(STATE) == 1,
                  "subscriber values")

    def exercise(self):
        self.setup_fields()
        self.decoding = True
        self.lookups, self.sent, self.walks, self.updates, self.depths = [], [], [], [], []
        self.freed, self.arrivals, self.active, self.turns = [], [], [], []
        self.cpu.mem_write(BODY, DATA+bytes([self.trailer]))
        Replay.call(self, LISTEN, (2, 13, 40, BODY, self.trailer), None, *self.field_services(), limit=130000)
        self.check_fields()


def check_frames(dest):
    names = {f"v64-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V64 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    packets, pixels = stock(data[0]), expected_pixels(*data[1:3])
    runs = 0
    for label in PROFILES:
        class Probe(Whole):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.trailer = int(thumb)
            r.exercise()
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v64")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 1664 field updates and 704 FileMgr deliveries")
    print("LIMIT: supplied inputs, owner slots, memory and services. No peer timing inferred.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
