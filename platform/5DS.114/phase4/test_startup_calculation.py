# SPDX-License-Identifier: GPL-2.0-or-later
"""V43. Follow the burst decision, storage properties and resource callback."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_R5, UC_ARM_REG_SP)

from test_startup_heap import PM_TASK, SEQ, STAGE
from test_startup_inventory import sample
from test_startup_notification import Notification, WIRE
from test_startup_resource import (EVENT, FIELD, FLAGS, LOG, OBJECT, PNG, SIGNAL, bundle,
                                   expected_pixels, neutral, snapshot, stock, v, verify_v33, words)
from test_startup_services import COMPLETE

STORAGE, PROPERTIES, PACKETS = 0x329400, 0x329800, 0x329a00
UNKNOWN = 0xffffffff
BODY = [(0xfe141e7e, 0xfe1428b6), (0xfe1450ba, 0xfe1451b6), (0xfe144e38, 0xfe144e60),
        (0xfe19e10c, 0xfe19e30c), (0xfe19dd82, 0xfe19dd86), (0xfe466168, 0xfe4661c8),
        (0xfe3c2d7a, 0xfe3c2da0), (0xfe3c2e76, 0xfe3c2e9c), (0xfe3c2ebe, 0xfe3c2ee4),
        (0xfe3c37f0, 0xfe3c3812), (0xfe3c3836, 0xfe3c38aa), (0xfe3c2f72, 0xfe3c2fd0),
        (0xfe1416cc, 0xfe1417d2), (0xfe19e6f4, 0xfe19e702)]
CASES = ("baseline", "normal", "ceiling", "numbers", "empty", "large", "absent",
         "waiting", "repeat", "changed")


class Calculation(Notification):
    schedule, delivery, source_order = "blocked", "late", "after"

    def setup_worker(self):
        super().setup_worker()
        self.code.extend(BODY)
        self.records, self.limits, self.selected, self.owners = [], [], [], []
        self.cached = []
        # Three modeled ShootStorage records. The first can take the
        # calculation path. The remaining two report unavailable.
        for i in range(8):
            self.store(OBJECT+0x48+4*i, PROPERTIES+16*i)
        for i in range(3):
            obj = STORAGE+256*i
            self.store(OBJECT+16+4*i, obj)
            unavailable = self.mode == "absent" or i != 0
            self.cpu.mem_write(obj, words(self.load(0xfe9f07a4), 0x3f, int(unavailable)))
        self.store(OBJECT+0x144, int(self.mode != "waiting"))
        self.store(OBJECT+0x1b0, 2400)
        self.store(OBJECT+0x1bc, 1)
        self.store(OBJECT+0xd0, 8192)
        self.store(OBJECT+0x364, 4096)
        self.store(OBJECT+0x1d8, {"baseline": 0, "ceiling": 4}.get(self.mode, 20))
        units = {"empty": 0, "large": 120000}.get(self.mode, 80)
        self.cpu.mem_write(STORAGE+12, words(units, 1024))
        number, folder = (9996, 1000) if self.mode == "numbers" else (100, 128)
        self.cpu.mem_write(STORAGE+28, words(number, 1, 1, folder))

    def step(self, cpu, pc, size, data):
        if pc == 0xfe141e7e:
            # Let this instruction run instead of taking the V41 shortcut.
            v.require(cpu.reg_read(UC_ARM_REG_R5) == OBJECT, "calculation return")
            self.limits.append(cpu.reg_read(UC_ARM_REG_R0))
            return
        if pc == 0xfe142726:
            sp = cpu.reg_read(UC_ARM_REG_SP)
            self.selected.append(tuple(self.load(sp+i) for i in (0xe0, 0x100, 0x108)))
        if pc == 0xfe466168:
            v.require(not cpu.reg_read(UC_ARM_REG_R3) and cpu.reg_read(UC_ARM_REG_R2) == 4,
                      "property size or flag")
            p = PACKETS+16*len(self.records)
            handle = cpu.reg_read(UC_ARM_REG_R0)
            self.records.append(((handle-PROPERTIES)//16, self.load(cpu.reg_read(UC_ARM_REG_R1))))
            self.pending.extendleft(reversed([
                (0xfe3f4510, (16,), p), (0xfe3f4528, (p+12, None, 4), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 2, p, 16), 0)]))
        if pc in (0xfe14277c, 0xfe1427c2, 0xfe141786):
            self.pending.appendleft((LOG, (0x44, 3), 0))
        if pc == 0xfe1428b6:
            offsets = (0x154, 0x158, 0x15c, 0x1f8, 0x220, 0x1fc)
            self.cached.append(tuple(self.load(OBJECT+offset) for offset in offsets))
        if pc in (0xfe1428b6, 0xfe1428cc, 0xfe1428ce, 0xfe1428d2):
            self.owners.append((pc, self.load(FIELD), self.load(FIELD+4)))
            if pc == 0xfe1428cc:
                v.require(cpu.reg_read(UC_ARM_REG_R3) == COMPLETE
                          and cpu.reg_read(UC_ARM_REG_R0) == 0x200, "resource completion owner")
        super().step(cpu, pc, size, data)

    def prepare(self, first_side, second_side):
        services, actions = super().prepare(first_side, second_side)
        if self.mode == "waiting" and self.visits == 1:
            # This visit must return before reaching the completion logger.
            for item in SIGNAL:
                services.remove(item)
        return services, actions

    def notify_count(self, index):
        value = (0x36, 0x45)[index]
        self.receive_words(self.samples[index], value, self.posted, None, range(4))
        self.words_in += 4
        self.samples_seen.append(value)
        self.events_in.append(EVENT)
        self.posted += 1
        self.process()

    def client(self):
        self.process()
        self.notify_count(0)
        if self.mode in ("waiting", "repeat", "changed"):
            waiting = self.mode == "waiting"
            self.expire(False)
            v.require(not self.depth() and self.posts == ([] if waiting else [1])
                      and self.load(FIELD) == (COMPLETE if waiting else 0)
                      and self.load(SEQ+32) == (0x200 if waiting else 0), "first completion")
            if waiting:
                v.require(not self.records and not self.cached, "published before storage ready")
                self.store(OBJECT+0x144, 1)
            if self.mode == "changed":
                self.store(STORAGE+12, 48)
            self.notify_count(int(self.mode == "changed"))

    def revisit(self):
        self.expire(False)
        self.verify_transport()
        changed, waiting = self.mode == "changed", self.mode == "waiting"
        twice = changed or waiting or self.mode == "repeat"
        n = 2 if twice else 1
        limit = {"baseline": 1, "ceiling": 4}.get(self.mode, 8)
        first, second = {"numbers": (3, 3), "empty": (0, 0), "large": (14998, 29998),
                         "absent": (UNKNOWN, UNKNOWN)}.get(self.mode, (8, 18))
        selection = [(first, second, limit)]
        if changed:
            selection.append((4, 10, 7))
        elif self.mode == "repeat":
            selection *= 2
        v.require(self.reads == ([6, 5] if changed else [6]*n)
                  and self.counts == ([8, 7] if changed else [8]*n)
                  and self.limits == ([8, 7] if changed else [limit]*n)
                  and self.selected == selection, "burst and storage decisions")

        caches = []
        for available, total, burst in selection:
            capped = min(available, burst)
            caches.append((total, UNKNOWN, UNKNOWN, capped, capped, total))
        v.require(self.cached == caches, "slot, burst and available caches")

        # Zero-initialized caches suppress unchanged values.
        records = [(3, second)] if second else []
        records.extend([(4, UNKNOWN), (5, UNKNOWN)])
        if second:
            records.extend([(1, min(first, limit)), (0, second)])
        if changed:
            records.extend([(3, 10), (1, 4), (0, 10)])
        v.require(self.records == records, "changed properties and order")
        for i, (slot, count) in enumerate(records):
            v.require(self.cpu.mem_read(PACKETS+16*i, 16)
                      == words(PROPERTIES+16*slot, 0, 4, count), "property packet")

        owners = [(0xfe1428d2, COMPLETE, 0x200)] if waiting else []
        owners.extend((pc, COMPLETE, 0x200) for pc in (0xfe1428b6, 0xfe1428cc, 0xfe1428ce))
        owners.append((0xfe1428d2, 0, 0x200))
        if twice and not waiting:
            owners.extend([(0xfe1428b6, 0, 0x200), (0xfe1428d2, 0, 0x200)])
        v.require(self.owners == owners and not self.load(FIELD) and not self.load(SEQ+32)
                  and self.posts == [1] and self.sent == [0, 1], "single completion")
        v.require(self.gates == [1]*n and self.words_in == 4*n and self.replies == n
                  and self.visits == self.posted == len(self.events_in) == n+1
                  and self.exits == int(waiting) and len(self.expiries) == n
                  and self.ticks == 11*n and not self.depth(),
                  "resource visits")


def check_frames(dest):
    names = {f"v43-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V43 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = inputs = visits = ticks = received = 0
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        wire = sample(data, packets, pixels, pool, thumb, ten, kind)
        for name in CASES:
            class Probe(Calculation):
                mode, samples = name, wire

            r = Probe(data, packets, thumb, pool, ten, kind, "first")
            r.finish_start(pixels)
            v.require(len(r.transmit) == len(WIRE), "extra IPC writes after startup")
            runs += 1
            received += r.words_in
            inputs += r.replies
            visits += r.visits
            ticks += r.ticks
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v43")
        print("PASS:", pool, thumb, ten, kind, "ten resource calculations")
    if dest:
        check_frames(dest)
    v.require((runs, received, inputs, visits, ticks)
              == (160, 832, 208, 368, 2288), "calculation coverage")
    print("PASS: 160 starts, 832 words, 208 deliveries, 368 resource visits, 2288 ticks")
    print("PASS: 16 deferred completions, 32 visits after completion, 160 callbacks")
    print("LIMIT: modeled storage, task queues and supplied traffic. No physical media.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
