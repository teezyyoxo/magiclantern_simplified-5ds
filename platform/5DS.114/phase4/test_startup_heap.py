# SPDX-License-Identifier: GPL-2.0-or-later
"""V34. Replay 5DS.114 startup ownership on the pinned V33 application."""
from collections import deque
from contextlib import contextmanager
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP

from test_manager_failure import Beyond, FLAGS, HEADER, LOG, Ordered, PM_TASK, SEQ, STAGE, TABLE
from test_power_inbox import FREE, LISTS
from test_services import STACK, STOP
from test_startup_factory import INBOX, LOCK, POST, RW, words
from test_v10 import READY
from test_v11 import Passive
from test_v13 import ABORT, BEGIN, FM, PM, SHUTDOWN
from test_v17_suite import PNG
from test_v18 import SCHEDULES, Startup, bundle, expected_pixels, neutral, snapshot, stock, v
import verify_v33

# 1.1.4 initialized data, default heap, nested pool and Thumb allocator locks.
DEFAULT, SPECIAL = 0x5840, 0x57c8
BASE, END, SIZE = 0x46c000, 0x168e000, 0x310000
ALLOC = 0xfe3f4510
INNER = [(0x186e, (), 0x99), (0x1872, (0x99,), 0)]
HEAP = [(0xc4c, 0xcd2), (0xf16, 0xf1a), (0xfb6, 0x1010), (0x1010, 0x10fe),
        (0x117a, 0x1180), (0x1734, 0x1762), (ALLOC, ALLOC+4)]
POOL = [(0xfe464784, 0xfe4647c4), (0xfe4647e8, 0xfe46480a),
        (0xfe4646dc, 0xfe4646e0), (0xfe3f4280, 0xfe3f4284)]
WORKER = [(0xfe465ab8, 0xfe465ad6), (0xfe465af4, 0xfe465afe), (0xfe3f4420, 0xfe3f4424)]


def pool_steps(addr, size):
    return [LOCK[0], *INNER, LOCK[1], (0xfe3f44f8, (addr, size), 0)]


class LostPost(Exception):
    """The modeled service rejected the stage post. Do not advance the fixture."""


class StartupHeap(Beyond):
    """Keep the same VM from the package entry to the last property link."""
    hold = None
    open_window = Passive.open_window
    sent_late = False
    rejection = 5

    def __init__(self, data, packets, thumb, pool, ten, kind, order, late=False):
        self.late = late
        self.pool, self.ten_first, self.event_kind = pool, ten, kind
        self.notice_order, self.seen, self.events = order, [], []
        # Skip RegisteredLink's post-start fixtures. They would reseed PM.
        Startup.__init__(self, data, packets, thumb, *SCHEDULES[0])

    @contextmanager
    def allow(self, *ranges):
        first = len(self.code)
        self.code.extend(ranges)
        try:
            yield
        finally:
            # Some inherited paths append additional persistent code ranges.
            del self.code[first:first+len(ranges)]

    def startup_sequence(self, gui):
        cpu = self.cpu
        v.require((self.load(0xfe0a0120), self.load(0xfe0a0124),
                   self.load(0xfe0a0128)) == (0xfeeaa720, 0x4000, 0x1a770), "RAM copy")
        for addr, size in ((DEFAULT, 8), (SPECIAL, 12), (0x5118, 32), (0xa2c8, 4)):
            self.copy(addr, 0xfeeaa720+addr-0x4000, size)
        v.require(self.load(DEFAULT) == self.load(SPECIAL) == 5 and not self.load(0x511c)
                  and not self.load(0xa2c8), "unexpected initial pools or manager")
        # Only the heads, split points and tail of this arena are accessed.
        # Leave the packaged loader and the GUI fixture mappings alone.
        for page in (BASE, BASE+SIZE, END-4096):
            cpu.mem_map(page, 4096 if page == END-4096 else 8192, RW)
        # Enter after unrelated hardware initialization. In the control only,
        # stop before the nested pool is requested. No recovery is presumed.
        end = 0xfe0ef76e if self.pool else 0xfe0ef766
        steps = [LOCK[0], *INNER, LOCK[1], (LOG, (0, 5, None, 0), 0)] if self.pool else []
        self.pending = deque(steps)
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        with self.allow(*HEAP, (0xfe0ef75e, end), (0xfe3f3eb8, 0xfe3f3ebc),
                        (0xfe464694, 0xfe4646e0), (0xfe3f4288, 0xfe3f428c)):
            cpu.emu_start(0xfe0ef75f, end, count=2000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == end and cpu.reg_read(UC_ARM_REG_SP) == STACK
                  and not self.pending and self.load(DEFAULT) == BASE and
                  self.load(BASE+28) == END-BASE, "heap initialization")
        sub = BASE+0x64
        v.require(self.load(SPECIAL) == (sub if self.pool else 5) and
                  (not self.pool or self.load(sub+28) == SIZE), "wrong secondary pool")
        # Predicted values are assertions only. Never supply them to the allocator.
        self.manager_addr = sub+0x64 if self.pool else sub
        self.machine_addr = sub+SIZE+12 if self.pool else sub+44
        self.buffer = self.manager_addr + (44 if self.pool else 88)
        self.next_block = self.machine_addr+44 if self.pool else self.buffer+1612
        self.stores = []
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.header_write, begin=HEADER, end=HEADER+7)
        super().startup_sequence(gui)

    def header_write(self, cpu, access, addr, size, value, unused):
        self.stores.append((cpu.reg_read(UC_ARM_REG_PC), addr, size, value))

    def factory_steps(self, calls):
        v.require([calls[i][0] for i in (0, 2, 6)] == [0xfe464784, 0x10ea, 0xfe464784],
                  "unexpected constructor services")
        return [*pool_steps(self.manager_addr, 32), calls[1], *INNER, *calls[3:6],
                *pool_steps(self.buffer, 1600), *calls[7:]]

    def signal(self, mask):
        if mask == 0x110:
            with self.allow(*HEAP, *POOL):
                super().signal(mask)
            v.require(self.stores == [(0xfe465e78, HEADER, 4, 0xfe0f15bd),
                                      (0xfe465e78, HEADER+4, 4, 8)], "unexpected startup stores")
            v.require(self.load(self.manager_addr+16) == self.buffer and
                      self.load(HEADER) == 0xfe0f15bd and self.load(HEADER+4) == 8,
                      "manager buffer or startup evidence")
        elif mask == 0x208:
            self.notify_manager()
        else:
            super().signal(mask)

    def file_setup(self):
        return [] if self.sent_late else super().file_setup()

    def register(self, index, count):
        if index == 4:
            return super().register(index, count)
        slot = self.next_block
        size = 16+4*count
        self.next_block += size+12
        if index == 3:
            self.power_packet = slot
        self.packets.append(slot)
        return [*INNER, (0xfe3f44e8, (slot+16, None, count*4), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 3, slot, size), 0)]

    def advance(self, index, services):
        if index == 1:
            if not self.sent_late:
                with self.allow(*HEAP):
                    super().advance(index, services)
            v.require(self.load(self.s["manager_start"]) == 1 and
                      self.load(self.s["machine"]) == self.machine_addr and
                      self.load(self.machine_addr+16) == (TABLE if self.sent_late else self.s["actions"]),
                      "manager not tracked")
            return
        if index == 0:
            # Stage zero also owns the serial descriptor tables below LISTS.
            self.cpu.mem_map(0x30000, 4096, RW)
            self.cpu.mem_write(LISTS, self.lists)
        super().advance(index, services)
        if index == 0:
            self.initial_messages()

    def run_notifier(self):
        self.cpu.emu_start(0xfe465d3f, 0xfe465d7a, count=1000)

    def preempt_notifier(self):
        cpu = self.cpu
        context = cpu.context_save()
        saved = bytes(cpu.mem_read(STACK-4096, 4100))
        self.advance(1, self.file_setup())
        v.require(not self.load(0x5118) and self.load(0x4934) == 1, "preemption boundary")
        self.sent_late = True
        self.check_subscription()
        self.register_subscriber()
        cpu.context_restore(context)
        cpu.mem_write(STACK-4096, saved)

    def notify_manager(self):
        # Stop the notifier immediately after its callback, before its sent flag.
        pm, cpu = self.manager_addr, self.cpu
        other = self.notice_order == "first"
        lost = self.notice_order == "rejected"
        self.code.extend([(0xfe465d3e, 0xfe465de0), (0xfe465b5a, 0xfe465b5e),
                          (0xfe34fb02, 0xfe34fc78), (0xfe34fe80, 0xfe34fe98)])
        if not other:
            Ordered.signal(self, 0x200)
        # A group-2 kind-13 record takes a worker turn but cannot clear bit 8.
        self.extra_notice(13, 0)
        v.require(self.load(SEQ+32) == (0x208 if other else 8) and not self.posts and
                  not self.load(0x5118) and not self.load(0x4934) and not self.load(0x4914),
                  "unrelated traffic advanced startup")

        def post(queue, index):
            v.require(not self.load(0x5118), "early sent flag")
            self.posts.append(index)
            return 0

        self.pending = deque([(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK])
        if lost:
            self.pending.extend(self.queue_steps(POST, (INBOX, 1), self.rejection))
            self.pending.append((LOG, (0, 22, None, self.rejection), 0))
        elif not other:
            self.pending.extend(self.queue_steps(POST, (INBOX, 1), post))
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3),
                            (2, self.event_kind, 0, 0)):
            cpu.reg_write(reg, val)
        self.store(STACK, 0)
        self.run_notifier()
        expected_mask = 0x102080 if self.sent_late else 0x200 if other else 0
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe465d7a and not self.pending and
                  not self.load(0x5118) and self.posts == ([] if other or lost or self.sent_late else [1])
                  and self.load(SEQ+32) == expected_mask, "unexpected post")
        if self.notice_order == "preempt":
            self.preempt_notifier()
        self.pending = deque([(STAGE, (PM_TASK, pm, 10, self.buffer+20, 20), 0)])
        cpu.emu_start(0xfe465d7b, STOP, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == STOP and cpu.reg_read(UC_ARM_REG_SP) == STACK
                  and not self.pending and self.load(0x5118) == self.load(pm+24) == 1,
                  "notifier failed to return")
        self.drain_notice(self.event_kind, 1)
        if lost:
            self.extra_notice(self.event_kind, 2)
            self.extra_notice(14-self.event_kind, 3)
            v.require(cpu.reg_read(UC_ARM_REG_SP) == STACK and not self.load(SEQ+32)
                      and self.load(SEQ+28) == self.load(0x5118) == 1 and not self.posts
                      and not any(self.load(a) for a in (0x4934, 0x4914, 0x4bb0,
                                  self.s["manager_start"], self.s["lifecycle"])),
                      "unexpected recovery after a rejected post")
            raise LostPost
        if other:
            Ordered.signal(self, 0x200)
        v.require(not self.load(pm+24) and self.posts == ([] if self.sent_late else [1])
                  and self.startup[-2:] == [0xfe0f15bc]*2, "wrong notification count")
        self.startup.pop()

    def extra_notice(self, kind, slot):
        pm = self.manager_addr
        self.call(0xfe465d3f, (2, kind, 0, 0, 0), None,
                  (STAGE, (PM_TASK, pm, 10, self.buffer+20*slot, 20), 0))
        self.drain_notice(kind, slot)

    def drain_notice(self, kind, slot):
        pm, packet = self.manager_addr, self.buffer+20*slot
        v.require(self.load(pm+20) == slot+1 and self.load(pm+24) == 1 and
                  self.cpu.mem_read(packet, 20) == words(2, kind, 0, 0, 0), "notice ring")
        service = {0: 0xfe34d8b2, 13: 0xfe34efb8, 14: 0xfe34f0c4}[kind]
        self.call(0xfe465ab9, (pm, 10, packet, 20), self.machine_addr,
                  (service, (pm, 0, 0), 0), *LOCK)
        v.require(not self.load(pm+24), "notice still pending")

    def initial_messages(self):
        # Retain the declared startup owner. Its packet allocation and free
        # are external services in Beyond. Its record and owner come from ROM.
        self.packets, self.nodes = [], {}
        pm = self.manager_addr
        self.code.extend([*WORKER, (0xfe350830, 0xfe3508f4), (0xfe34f856, 0xfe34f97a),
                          (0xfe0efd1e, 0xfe0efd20), (0xfe34d592, 0xfe34d6cc),
                          (0xfe3518f0, 0xfe35190e), (0xfe34ff1a, 0xfe35008a),
                          (0xfe0f039a, 0xfe0f03a0), (0xfe0f03fc, 0xfe0f0402),
                          (0xfe5a7d10, 0xfe5a7d28)])
        packet, record = PM+0x800, self.next_block
        self.call(0xfe465ab9, (pm, 14, 0, 1), self.machine_addr)
        v.require(self.load(0xa338) == 1 and not self.load(0xa334) and
                  self.load(packet) == 0x80030002, "first manager packet")
        with self.allow(*HEAP):
            self.call(0xfe465ab9, (pm, 0, packet, 32), self.machine_addr, *INNER,
                      (0xfe3f4528, (record+4, packet+28, 4), self.copy), *INNER,
                      (FREE, (packet,), 0))
        self.next_block += 84
        v.require(self.load(record) == 0x80030002 and self.load(record+24) == record+48
                  and self.load(self.machine_addr+16) == TABLE, "stage zero changed the table")

    def previous_clients(self):
        # Consume all three older packets in post order. Keep shared records
        # in the same lists as the power client. Model unrelated value services.
        def value(key, dst, length):
            self.store(dst, PM+0x900)
            self.store(length, 4)
            return 0

        v.require(len(self.packets) == 4 and self.packets[3] == self.power_packet, "packet order")
        for packet, count, slot in zip(self.packets, (11, 37, 4), (0x4528, FM+56, 0x451c)):
            token = self.next_block
            self.next_block += 24+12*count
            steps = list(INNER)
            if count == 37:
                steps.append((LOG, (0x24, 3, None, token), 0))
            v.require(self.load(packet+12) == count, "wrong client size")
            for i in range(count):
                key = self.load(packet+16+4*i)
                if key not in self.nodes:
                    steps.extend(INNER)
                    self.nodes[key] = []
                    self.next_block += 48
                self.nodes[key].insert(0, (token+12+i*12, token))
                if key < 0x80000000:
                    steps.extend([(0xfe46a386, (key, None, None), value),
                                  (self.load(packet) & ~1, (key, self.load(packet+4), PM+0x900, 4), 0)])
            with self.allow(*HEAP):
                self.call(0xfe465ab9, (self.manager_addr, 3, packet, 16+count*4),
                          self.machine_addr, *steps, (FREE, (packet,), 0), limit=40000)
            v.require(self.load(slot) == token and self.load(token) == count and
                      self.load(self.machine_addr+16) == self.s["actions"] and
                      not self.load(0x4914) and not self.load(self.s["lifecycle"]),
                      "earlier client displaced tracking")

    def check_subscription(self):
        if not self.events:
            super().check_subscription()
        else:
            v.require(self.sent_late and self.load(self.machine_addr+16) == TABLE,
                      "lost subscriber after resuming notifier")

    def register_subscriber(self):
        # Use the real list heads retained by Constructed and the two stock
        # owner defaults. No owner token or startup mask is written by Python.
        cpu, pm, machine = self.cpu, self.manager_addr, self.machine_addr
        self.previous_clients()
        self.code.extend([(0xfe0f2c68, 0xfe0f2d3c),
                          (0xfe4661f4, 0xfe466226), (0xfe0f2a26, 0xfe0f2a80), (0xfe0f2a9c, 0xfe0f2c36),
                          (0xfe2e1458, 0xfe2e14a4), (0xfe350a5a, 0xfe350b1c),
                          (0xfe34fd24, 0xfe34ff1a), (0xfe2e1350, 0xfe2e1406),
                          (0xfe34d714, 0xfe34d8b2), (0xfe3500bc, 0xfe350176),
                          (0xfe2de7e2, 0xfe2de7f8), (0xfe2ddb94, 0xfe2ddbb4)])
        base = self.buffer+1612 if self.pool else self.next_block
        record = self.next_block if self.pool else base+20
        steps = pool_steps(base, 8)
        for i in range(2):
            steps.extend([*INNER, (0xfe3f4528, (record+84*i+4, 0xfe9fbf30+16*i, 4), self.copy),
                          *INNER])
        with self.allow(*HEAP, *POOL):
            self.call(0xfe2e1459, (), None, *steps, limit=5000)
        self.token = record+168
        v.require(self.load(0xa344) == base and self.load(base) == record+48 and
                  self.load(base+4) == record+132 and not self.load(0x4914) and
                  not self.load(self.s["lifecycle"]) and self.load(machine+16) == self.s["actions"],
                  "unexpected owner table or premature subscriber")
        for pc, name in ((0xfe34ff1a, "register"), (0xfe0f2a20, "publish"),
                         (0xfe350004, "link"), (0xfe0f2c7a, "default")):
            cpu.hook_add(UC_HOOK_CODE, self.observe, name, begin=pc, end=pc)
        log = (LOG, (0, 22), 0)
        steps = [*INNER, BEGIN, log, *INNER, log, *INNER, (FREE, (self.power_packet,), 0)]
        with self.allow(*HEAP):
            self.call(0xfe465ab9, (pm, 3, self.power_packet, 40), machine, *steps, limit=10000)
        v.require(self.events == ["register", "publish", "link", (SHUTDOWN, 255),
                                  "link", "link", (ABORT, 0xffffffff), "link", "link", "link"],
                  "default callback or publication order")
        shared = []
        for i in range(6):
            key = self.load(0xfe742874+i*4)
            if key in self.nodes:
                shared.append(key)
            self.nodes.setdefault(key, []).insert(0, (self.token+12+12*i, self.token))
        v.require(shared == [0x8000001d, 0x8003000b], "changed shared keys")
        v.require(len(self.nodes) == 52 and sum(map(len, self.nodes.values())) == 58,
                  "missing registration nodes")
        for key, nodes in self.nodes.items():
            head = self.load(nodes[0][0]+4)
            self.call(0xfe34d5e7, (key,), head-28)
            ring = [head] + [node for node, _ in nodes]
            for i, node in enumerate(ring):
                v.require(self.load(node) == ring[(i+1) % len(ring)] and
                          self.load(node+4) == ring[i-1], "incorrect list links")
            for node, owner in nodes:
                v.require(self.load(node+8) == owner, "wrong subscriber token")

    def observe(self, cpu, pc, size, event):
        v.require(self.load(self.machine_addr+16) == TABLE, "stock dispatch was not restored")
        if event != "register":
            v.require(self.load(self.s["lifecycle"]) == self.token and
                      self.load(self.token+4) == self.s["observe_power"] and
                      self.load(0x4914) == (0 if event == "publish" else self.token),
                      "untracked shutdown subscriber")
        if event == "default":
            v.require(cpu.reg_read(UC_ARM_REG_R3) == 4, "wrong default length")
            event = (cpu.reg_read(UC_ARM_REG_R0), self.load(cpu.reg_read(UC_ARM_REG_R2)))
        self.events.append(event)

    def finish_start(self, pixels):
        if not self.late and not self.sent_late:
            self.register_subscriber()
        self.start(pixels)
        if self.late:
            self.register_subscriber()
        v.require(len(self.stores) == 2 and self.load(READY) == self.load(self.s["manager_start"]) == 1 and
                  self.load(self.machine_addr+16) == TABLE and self.load(0x4914) == self.token and
                  self.load(self.token+4) == self.s["observe_power"] and
                  self.load(self.s["lifecycle"]) == self.token and
                  self.load(HEADER) == 0xfe0f15bd and self.load(HEADER+4) == 8,
                  "lost manager or subscription")


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    passed = blocked = 0
    frames = set()
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        label = "nested" if pool else "fallback"
        for order, late in (("first", False), ("first", True), ("last", False),
                            ("last", True), ("preempt", False)):
            r = StartupHeap(data, packets, thumb, pool, ten, kind, order, late)
            r.finish_start(pixels)
            passed += 1
            print("TRACKED", label, thumb, ten, kind, order, late, len(r.nodes),
                  *(hex(a) for a in (r.manager_addr, r.machine_addr, r.power_packet, r.token)))
            if dest and not thumb and ten and kind == 14:
                name = f"{label}-{order}-" + ("after" if late else "before")
                snapshot(r, pixels, dest, name, "v34")
                frames.add("v34-" + name + ".png")
        try:
            StartupHeap(data, packets, thumb, pool, ten, kind, "rejected")
        except LostPost:
            blocked += 1
            print("PENDING: stage post rejected", label, thumb, ten, kind)
        else:
            raise AssertionError("rejected post advanced")
    if dest:
        v.require(len(frames) == 10 and {f.name for f in dest.iterdir()} == frames and
                  all(sha256((dest/f).read_bytes()).hexdigest() == PNG for f in frames),
                  "V34 startup captures")
    v.require((passed, blocked) == (80, 16), "startup coverage")
    print("PASS: 40 nested, 40 fallback controls, 16 rejected posts")
    print("LIMIT: modeled scheduling, services, external payloads and frees. No camera evidence.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
