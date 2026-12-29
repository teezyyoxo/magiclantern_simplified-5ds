# SPDX-License-Identifier: GPL-2.0-or-later
"""V61. Deliver four drive properties before and after a matching registration."""
from gc import collect
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_R6, UC_ARM_REG_SP

from test_services import REGS, Replay
from test_startup_defaults import FM, FM_TASK, GIVE, TAKE
from test_startup_drive_activity import BASE, KEYS, REG, SEND, words
from test_startup_heap import FREE, HEAP, INNER, LOG, PM_TASK
from test_startup_vectors import (FLAGS, PNG, PROFILES, Ordered, bundle, expected_pixels,
                                  neutral, snapshot, stock, v, verify_v33)

FIRST = 0x367000
TOKEN, STATE = BASE+132, BASE+140
CALLBACK, PUBLISH = 0xfe3e02af, 0xfe3e02a7
BUILDER = [(REG, 0xfe465c76), (0xfe465a94, 0xfe465ab8)]
ALLOC, COPY = 0xfe3f4510, 0xfe3f44e8
MANAGER = 0xfe465ab9


class Delivery(Ordered):
    delivering = False

    def packet_steps(self, ptr):
        self.code = [(a, b) for a, b in self.code if not any(a <= p < b for p in (SEND, ALLOC, COPY))]
        self.code.extend(BUILDER)
        return [(ALLOC, (32,), ptr), (COPY, (ptr+16, None, 16), self.copy),
                (SEND, (PM_TASK, self.manager_addr, 3, ptr, 32), 0)]

    def setup_steps(self):
        steps = super().setup_steps()
        self.cpu.mem_map(FIRST, 4096)
        index = next(i for i, step in enumerate(steps) if step[0] == REG)
        steps[index:index+1] = self.packet_steps(FIRST)
        return steps

    def step(self, cpu, pc, size, data):
        if pc == REG and cpu.reg_read(REGS[2]) == CALLBACK:
            args = tuple(cpu.reg_read(r) for r in REGS) + (self.load(cpu.reg_read(UC_ARM_REG_SP)),)
            v.require(args[1:] == (4, CALLBACK, 0, PUBLISH), "builder arguments")
            self.builder = args
        if not self.delivering:
            return super().step(cpu, pc, size, data)
        if pc == 0xfe34d7cc:
            node = cpu.reg_read(UC_ARM_REG_R6)
            self.walk.append((node, self.load(node+8)))
        if pc == CALLBACK-1:
            self.drives.append(tuple(cpu.reg_read(r) for r in REGS))
        if pc == 0xfe465ce2:
            self.power_requests.append((cpu.reg_read(REGS[0]), self.load(cpu.reg_read(REGS[1]))))
        if pc == SEND:
            args = tuple(cpu.reg_read(r) for r in REGS[1:]) + (self.load(cpu.reg_read(UC_ARM_REG_SP)),)
            if args[1] == 5:
                self.acks.append(args)
            else:
                self.files.append(args)
        # The ordered fixture handles unrelated startup defaults specially.
        # Here run the actual subscriber, including its FileMgr queue check.
        Replay.step(self, cpu, pc, size, data)

    def subscribe(self, ptr):
        pm = self.manager_addr
        old = self.load(TOKEN)
        v.require(self.cpu.mem_read(ptr, 32) == words(CALLBACK, 0, PUBLISH, 4, *KEYS),
                  "drive registration")
        steps = list(INNER)
        for key in KEYS:
            if key not in self.nodes:
                steps.extend(INNER)
        with self.allow(*HEAP):
            self.call(MANAGER, (pm, 3, ptr, 32), self.machine_addr, *steps, (FREE, (ptr,), 0),
                      limit=20000)
        owner = self.load(TOKEN)
        v.require(owner and owner != old and self.load(owner) == 4
                  and self.load(owner+4) == CALLBACK and self.load(0x4914) == self.token,
                  "published drive token")
        for i, key in enumerate(KEYS):
            nodes = self.nodes.setdefault(key, [])
            nodes.insert(0, (owner+12+i*12, owner))
            head = self.load(nodes[0][0]+4)
            self.call(0xfe34d5e7, (key,), head-28)
            ring = [head] + [node for node, _ in nodes]
            for j, node in enumerate(ring):
                v.require(self.load(node) == ring[(j+1) % len(ring)] and
                          self.load(node+4) == ring[j-1], "subscriber links")
            v.require(all(self.load(node+8) == token for node, token in nodes), "subscriber identity")

    def notify_drive(self, index, value, result):
        key, pm, owner = KEYS[index], self.manager_addr, self.load(TOKEN)
        nodes = self.nodes[key]
        record = self.load(nodes[0][0]+4)-28
        v.require(not self.load(record+12) and self.load(pm+28) == 0xffffffff, "prior retirement")
        # Present an inline four-byte value and schedule accepted messages in send order.
        self.store(record+4, value)
        self.store(record+8, 4)
        self.walk, self.drives, self.acks, self.files = [], [], [], []
        steps = [(0xfe52a4cc, (1,), 0)]

        def ack(token):
            return SEND, (PM_TASK, pm, 5, token, key), 0

        log = (LOG, (None, 3, None, key), 0)
        expected = []
        if index == 0:
            file_owner = self.load(FM+56)
            if self.load(FM+204) != value:
                steps.append((LOG, (0x24, 22, None, key), 0))
            steps.extend([(SEND, (FM_TASK, FM, 1, key, record+4), 0), log])
            if self.load(0x491c) not in (0, value):
                steps.extend([(0xfe465ce2, (0x80020001, None, 4), 0), (LOG, (0x8c, 22), 0)])
            steps.extend([ack(self.token), log])
            expected.append(self.token)
        for _ in range(self.copies):
            steps.extend([ack(owner), log])
            expected.append(owner)
        self.call(0xfe34d715, (pm, key, 1), self.machine_addr, *steps, limit=10000)
        v.require(self.walk == list(reversed(nodes)) and self.load(record+12) == len(nodes)
                  and self.drives == [(key, 0, record+4, 4)]*self.copies, "notification order")
        if index == 0:
            v.require(self.files == [(FM, 1, key, record+4)], "file post")
            self.call(0xfe5a7dc7, self.files[0], self.file, TAKE, (LOG, (0x24, 2), 0),
                      ack(file_owner), GIVE, limit=5000)
            v.require(self.load(0x491c) == value, "power observer value")
            expected.append(file_owner)
        else:
            v.require(not self.files, "extra file post")
        self.drive_state[(0, 2, 3, 1)[index]] = result
        v.require(self.cpu.mem_read(STATE, 16) == words(*self.drive_state), "property values")
        v.require(self.acks == [(pm, 5, token, key) for token in expected]
                  and len(expected) == len(nodes), "acknowledgment tokens")
        for i, args in enumerate(self.acks, 1):
            left = len(nodes)-i
            release = [] if left else [(0xfe52a552, (1,), 0)]
            self.call(MANAGER, args, self.machine_addr, (LOG, (None, 3, None, key, self.load(args[2]+4)), 0),
                      *release)
            v.require(self.load(record+12) == left and self.load(pm+28) == (key if left else 0xffffffff),
                      "acknowledgment retirement")

    def prepare_delivery(self):
        self.power_requests = []
        v.require(not self.load(TOKEN) and [len(self.nodes.get(k, [])) for k in KEYS] == [2, 0, 0, 0],
                  "initial subscribers")
        self.drive_state = [self.load(STATE+4*i) for i in range(4)]
        self.code.extend([(0xfe3e02a6, 0xfe3e0314), (0xfe5a7d28, 0xfe5a7dc6)])

    def exercise(self):
        # Ordered startup submits once. Repeat only the registration with
        # the same arguments after observing the single-registration case.
        self.prepare_delivery()
        for self.copies, ptr in enumerate((FIRST, FIRST+32), 1):
            if ptr != FIRST:
                self.call(REG | 1, self.builder, 0x80000000, *self.packet_steps(ptr))
            self.subscribe(ptr)
            self.delivering = True
            self.notify_drive(0, self.copies, 1)
            self.notify_drive(1, self.copies, self.copies-1)
            self.notify_drive(2, 100+self.copies, 100+self.copies)
            self.notify_drive(3, self.copies, self.copies-1)
            self.delivering = False
        self.delivering = True
        for value, result in ((3, 2), (4, 1), (5, 1)):
            self.notify_drive(1, value, result)
        self.delivering = False
        v.require(self.power_requests == [(0x80020001, 0)], "shared property change")


def check_frames(dest):
    names = {f"v61-{heap}-{label}.png" for heap in ("nested", "fallback") for label in PROFILES}
    v.require({p.name for p in dest.iterdir()} == names, "V61 capture set")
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
        class Probe(Delivery):
            profile_name = label

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe(data, packets, thumb, pool, ten, kind, "last")
            r.check_path()
            r.check_lines(1)
            r.finish_start(pixels)
            r.exercise()
            runs += 1
            if dest and not thumb and ten and kind == 14:
                heap = "nested" if pool else "fallback"
                snapshot(r, pixels, dest, f"{heap}-{label}", "v61")
            interrupts = r.interrupts
            del r
            collect()
        print("PASS:", label, "16 menus, controller replies per start", interrupts)
    v.require(runs == 64, "ordered coverage")
    if dest:
        check_frames(dest)
    print("PASS: 64 verified menus, 128 registrations, 704 notifications, 1152 drive callbacks")
    print("LIMIT: ordered startup, repeated builder call, supplied values and message schedule.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
