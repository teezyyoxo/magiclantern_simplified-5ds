# SPDX-License-Identifier: GPL-2.0-or-later
"""V41. Feed isolated 5DS.114 sender samples to the active startup receiver."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R5,
                               UC_ARM_REG_R6, UC_ARM_REG_SP)

from test_startup_inventory import COUNT, SUM_LOG, inventory, sample
from test_startup_request import (CURRENT, FIELD, FLAGS, INBOX, OWNER, PNG, POSTED,
                                  SEQ, SLOT, STOP, THREAD, WAIT, WIRE, Request, bundle,
                                  expected_pixels, neutral, snapshot, stock, v, verify_v33, words)
from test_startup_resource import OBJECT, TABLE

REGISTRATION, INSTALLED = 0xfe0efe92, 0xfe0efe96
LIST = 0x329100
CALC = [(0xfe141d4e, 0xfe141e80), (0xfe356a16, 0xfe356a1e), (0xfe356a6e, 0xfe356a7c),
        (0xfe355cc8, 0xfe355cd0), (0xfe355120, 0xfe355154), (0xfe414b1e, 0xfe414b38),
        (0xfe152768, 0xfe15278c), (0xfe152924, 0xfe152b2a)]
CASES = {"before": "quiet", "crossing": "inside", "registered": "inside",
         "sending": "inside", "split": "split", "repeat": "returning",
         "waiting": "pending", "late": "blocked"}


class Notification(Request):
    def run_request(self):
        inventory(self)
        self.reads, self.counts, self.samples_seen = [], [], []
        self.skipped = self.words_in = 0
        if self.delivery not in ("before", "crossing", "registered"):
            return super().run_request()
        cpu = self.cpu
        cpu.emu_start(0xfe0efe73, REGISTRATION, count=1500)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == REGISTRATION and self.load(TABLE+12) == 2
                  and not self.requests and not self.depth(), "before registration")
        if self.delivery == "before":
            self.incoming(0, REGISTRATION, registered=False)
        elif self.delivery == "crossing":
            self.incoming(0, REGISTRATION, range(3))
        cpu.emu_start(REGISTRATION | 1, INSTALLED, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == INSTALLED and self.load(TABLE+12) == 3
                  and not self.requests and not self.depth(), "registration complete")
        if self.delivery != "before":
            self.incoming(0, INSTALLED, range(3, 4) if self.delivery == "crossing" else range(4))
        cpu.emu_start(INSTALLED | 1, WAIT, count=10000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == WAIT and self.load(CURRENT) == THREAD
                  and self.requests == [0x4802] and self.transmit == WIRE and not self.local
                  and self.depth() == self.initial_depth-1, "request after early traffic")
        self.complete(WAIT)
        cpu.emu_start(WAIT | 1, POSTED, count=3000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == POSTED and self.load(CURRENT) == OWNER
                  and self.local == 1 and self.depth() == self.initial_depth, "local post")
        cpu.emu_start(POSTED | 1, STOP, count=5000)

    def incoming(self, index, resume=None, positions=range(4), *, registered=True):
        # Receive the actual four port writes from the isolated fixture. The
        # delivery time and decision to invoke a sender are test inputs.
        which = len(self.samples_seen) + (2 if self.delivery == "repeat" else 0)
        value = (0x36, 0x45, 0x43, 0x43)[which]
        self.receive_words(self.samples[which], value, index, resume, positions, registered=registered)
        self.words_in += len(positions)
        if positions.stop == 4:
            self.samples_seen.append(value)
        if not registered:
            v.require(not self.replies and not self.depth(), "unregistered notification delivered")

    def setup_worker(self):
        super().setup_worker()
        self.code.extend([*COUNT, *CALC])
        # A three-node list, the device configuration and the upper bound
        # are supplied. Run the stock category counts and calculation.
        self.store(OBJECT+0x80, LIST)
        self.store(LIST+12, LIST+32)
        for i, category in enumerate((0, 7, 9)):
            node = LIST+32*(i+1)
            self.store(node+24, category)
            self.store(node+4, node+32 if i < 2 else LIST+8)
        self.store(OBJECT+0xd0, 1)
        self.store(OBJECT+0xe0, 100)
        self.copy(0xbaf8, 0xfeeaa720+0xbaf8-0x4000, 36)
        self.store(0xbb14, 100)

    def step(self, cpu, pc, size, data):
        if pc in (0xfe144e60, 0xfe141e5e, 0xfe19e688):
            raise AssertionError("unexpected local sender on primary path")
        if pc == 0xfe14291e:
            self.skipped += 1
        if pc == 0xfe141d4e:
            self.pending.extendleft(reversed([
                SUM_LOG, (0xfe15279e, (OBJECT,), 0),
                (0xfe3f44e8, (None, OBJECT+0x244, 5), self.copy),
                (0xfe3f44f0, (10000, 0, 100, 0), 100)]))
            return
        if pc == 0xfe141e78:
            base = cpu.reg_read(UC_ARM_REG_SP)+16
            remote = self.samples_seen[-1] & 15
            v.require(cpu.mem_read(base, 12) == words(3, 6, remote) and self.load(SLOT+28) == remote
                      and self.load(base+20) == 3, "active resource inputs")
            self.reads.append(remote)
        if pc == 0xfe1529fa:
            peer = self.reads[-1]
            count = cpu.reg_read(UC_ARM_REG_R5)
            v.require(cpu.reg_read(UC_ARM_REG_R6) == 3+peer
                      and count == (3+peer-1 if peer >= 4 else peer), "count selection")
            self.counts.append(count)
        if pc == 0xfe141e7e:
            # Resume the V39 completion tail after the newly covered work.
            v.require(cpu.reg_read(UC_ARM_REG_R5) == OBJECT, "calculation return")
            cpu.reg_write(UC_ARM_REG_PC, 0xfe1428b7)
            return
        super().step(cpu, pc, size, data)

    def revisit(self):
        super().revisit()
        values = [0x36, 0x45] if self.early or self.delivery == "before" else [0x36]
        if self.delivery == "repeat":
            values = [0x43, 0x43]
        v.require(self.samples_seen == values and self.reads == [values[-1] & 15]
                  and len(self.counts) == 1 and self.skipped == len(self.selectors) > 0
                  and self.load(INBOX) == THREAD
                  and self.words_in == 4*(self.replies+int(self.delivery == "before"))
                  and self.sent == [0, 1] and not self.load(FIELD) and not self.load(SEQ+32),
                  "notification history")



def check_frames(dest):
    names = {f"v41-{heap}-{case}.png" for heap in ("nested", "fallback") for case in CASES}
    v.require({p.name for p in dest.iterdir()} == names, "V41 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    runs = early = inputs = visits = ticks = received = 0
    for pool, thumb, ten, kind, order in product(FLAGS, FLAGS, FLAGS, (0, 14), ("before", "after")):
        wire = sample(data, packets, pixels, pool, thumb, ten, kind)
        for name, timing in CASES.items():
            class Probe(Notification):
                source_order, delivery, schedule, samples = order, name, timing, wire

            r = Probe(data, packets, thumb, pool, ten, kind, "first" if order == "after" else "last")
            r.finish_start(pixels)
            v.require(len(r.transmit) == len(WIRE), "extra IPC writes after startup")
            runs += 1
            received += r.words_in
            early += r.exits
            inputs += r.replies
            visits += r.visits
            ticks += r.ticks
            if dest and not thumb and ten and kind == 14 and order == "before":
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{name}", "v41")
        print("PASS:", pool, thumb, ten, kind, order, "eight notification schedules")
    if dest:
        check_frames(dest)
    v.require((runs, received, inputs, early, visits, ticks)
              == (256, 1792, 416, 160, 704, 8096), "notification coverage")
    print("PASS: 256 starts, 1792 words, 416 routed messages, 32 before registration")
    print("PASS: 160 early returns, 704 resource visits, 8096 timer ticks")
    print("LIMIT: supplied arrival times and sender calls. No secondary processor or physical link.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
