# SPDX-License-Identifier: GPL-2.0-or-later
"""V44. Deliver selected property defaults and stage-one file messages."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R6, UC_ARM_REG_SP)

from test_services import REGS, STOP
from test_startup_heap import FREE, HEAP, INNER, LOG, PM, PM_TASK, STAGE
from test_startup_queue import FLAGS, NativeQueue, Q, SEQ, bundle, stock, v, verify_v33
from test_startup_services import COMPLETE, FM, FM_TASK
from test_startup_stage_owner import LOCK, LOCK_STEPS, MISS, Measured, StageOwner

KEY = 0x2040008
READ = 0xfe3f4488
SEND = 0xfe0f0a5c
HANDLERS = [(0xfe31c408, 0xfe31c424), (0xfe5a7d2a, 0xfe5a7e04),
            (0xfe31cba0, 0xfe31d6a0), (0xfe31e868, 0xfe31eada),
            (0xfe31c574, 0xfe31c5a8), (READ, READ+4), (0x2444, 0x2458),
            (0xfe3f44a0, 0xfe3f44a4), (0x246a, 0x247e)]


class Clients:
    repeating = False
    timing = "early"

    def initial_messages(self):
        super().initial_messages()
        self.code.extend(HANDLERS)
        self.file_queue, self.file_history, self.completions = deque(), [], []

    def register(self, index, count):
        if index == 1 and not self.repeating:
            # Predict the 32-byte machine allocation and its 12-byte header.
            self.file = self.next_block
            self.next_block += 44
        return super().register(index, count)

    def file_setup(self):
        steps = super().file_setup()
        if not self.repeating:
            i = next(i for i, s in enumerate(steps) if s[0] == 0xfe31c408)
            steps[i:i+1] = INNER
        return steps

    def step(self, cpu, pc, size, data):
        if pc == 0xfe5a7d28 and cpu.reg_read(UC_ARM_REG_R0) == KEY:
            # Execute this subscriber in place of the V34 service model.
            addr, args, _ = self.pending.popleft()
            v.require(addr == pc and args == (KEY, FM, PM+0x900, 4), "file property")
            self.pending.appendleft((STAGE, (FM_TASK, FM, 1, KEY, PM+0x900), 0))
            return
        if pc == 0xfe34d7cc and hasattr(self, "notified"):
            node = cpu.reg_read(UC_ARM_REG_R6)
            self.notified.append((node, self.load(node+8)))
        if pc == STAGE:
            task = cpu.reg_read(UC_ARM_REG_R0)
            args = tuple(cpu.reg_read(r) for r in REGS[1:]) + (self.load(cpu.reg_read(UC_ARM_REG_SP)),)
            if task == PM_TASK and args[1] == 5 and hasattr(self, "acks"):
                self.acks.append(args)
            if task == FM_TASK:
                self.file_queue.append(args)
        if pc == COMPLETE-1 and getattr(self, "in_file", False):
            self.completions.append((cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(UC_ARM_REG_R0)))
        super().step(cpu, pc, size, data)

    def dispatch_file(self):
        args = self.file_queue.popleft()
        kind = args[1]
        state = self.load(self.file+28)
        log = (LOG, (0x24, 3), 0)
        # Execute state dispatch. Property lookup, drive handling and
        # service calls below remain modeled. State two has no 0 or 2 action.
        if state == 2 and kind != 1:
            steps = [(LOG, (0x24, 6, None, 2), 0)]
        elif kind == 1:
            steps = [(0xfe3f44e0, (0x156, 0), 0), log]
        elif kind == 0:
            steps = [log, (0xfe4662b6, (5,), 1), (LOG, (0x24, 6), 0),
                     (0xfe3f4aea, (None, None), 0)]
        else:
            steps = [log, (0xfe46e86a, (0x24, 28, 0xfe5adaf5), 0),
                     (0xfe5ae610, (FM+0x88,), 0), (0xfe31d786, (FM, 1), 0),
                     (0xfe31d786, (FM, 2), 0), (LOG, (0x24, 5), 0)]
        if state == 0 and kind in (1, 2):
            steps.extend(MISS if self.repeating else [(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK_STEPS])
        if kind == 1:
            steps.append((0xfe3f4480, (0x156,), 0))
        self.in_file = True
        self.call(0xfe5a7dc7, args, 0 if state == 2 and kind != 1 else self.file, *steps, limit=5000)
        self.in_file = False
        current = self.load(self.file+28)
        v.require(current == (2 if kind == 2 else state), "file state transition")
        if kind == 1 and not state:
            v.require(not self.load(FM+60) and not self.load(FM+64), "first file callback retained")
        self.file_history.append((kind, current, self.load(FM+64), self.load(SEQ+32)))

    def previous_clients(self):
        if not self.nodes:
            super().previous_clients()

    def register_subscriber(self):
        if not self.events:
            super().register_subscriber()

    def run_stage(self, start):
        # Pause the sequencer on its dedicated stack. Consume the first
        # three property packets on the separate worker stack.
        if self.timing != "late" and self.received == [0]:
            pause = SEND if self.timing == "early" else 0xfe5a8040
            cpu = self.cpu
            cpu.emu_start(start, pause, count=5000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == pause and len(self.file_queue) == int(self.timing == "between"),
                      "pre-send boundary")
            saved, pending = cpu.context_save(), self.pending
            self.previous_clients()
            cpu.context_restore(saved)
            self.pending = pending
            start = pause | 1
        super().run_stage(start)

    def check_file(self):
        initial = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        expected = initial * (1+int(self.repeating))
        index = {"early": 0, "between": 1, "late": len(expected)}[self.timing]
        expected.insert(index, (FM, 1, KEY, PM+0x900))
        v.require(list(self.file_queue) == expected and self.load(FM+8) == self.file
                  and self.load(self.file+16) == 0xfe9fa1b0 and not self.load(self.file+28),
                  "file machine and submission order")
        while self.file_queue:
            self.dispatch_file()
        early = self.timing != "late"
        calls = [(0xfe31d1c7, 0x80)] if early else []
        calls.append((0xfe31eac9, 0x2000))
        remaining = 0xc00 if self.repeating else 0x100000 if early else 0x100080
        v.require(self.completions == calls and self.load(SEQ+32) == remaining
                  and self.load(FM+60) == COMPLETE and self.load(FM+64) == 0x2000
                  and self.load(self.file+28) == 2 and self.load(Q+16) == 10,
                  "file callback ownership")

    def rendezvous(self):
        # The harness chooses when the 0x480a callback runs.
        steps = MISS if self.repeating else [(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK_STEPS]
        with self.allow((0xfe0efcf8, 0xfe0efd1e), (0xfe3f3daa, 0xfe3f3db4)):
            self.call(self.load(0xfe0f0754), (), None, LOCK_STEPS[0], *steps, (0x1872, (0x99,), 0))

    def signal(self, mask):
        if mask == 0x80:
            self.register_subscriber()
            self.check_file()
            self.probe_delivery()
        elif mask == 0x2000:
            v.require(self.load(FM+64) == mask, "missing file startup")
        elif mask == 0x100000:
            self.rendezvous()
            if self.timing == "late":
                v.require(self.load(SEQ+32) == 0x80 and not self.posts and self.load(Q+16) == 10,
                          "unexpected late completion")
                raise Measured
            v.require(not self.load(SEQ+32) and self.posts == [2], "missing stage two")
        else:
            super().signal(mask)

    def probe_delivery(self):
        # Exercise a separate key for each repeated registration size.
        key, slot = (0x80040041, 0x4528) if self.event_kind else (0x80010005, 0x451c)
        nodes = self.nodes[key]
        record = self.load(nodes[0][0]+4)-28
        owner = self.load(slot)
        v.require(self.load(record+8) == self.load(record+12) == 0
                  and self.load(self.manager_addr+28) == 0xffffffff and nodes[0][1] == owner,
                  "initial property state")
        before = self.load(SEQ+32)
        self.notified, self.acks = [], []
        if not self.event_kind:
            self.cpu.mem_map(0x1b000, 4096)
        # Supply a four-byte property value and invoke the stock notification walk.
        self.store(record+4, 7)
        self.store(record+8, 4)
        steps = [(0xfe52a4cc, (1,), 0)]
        for _ in nodes:
            if self.event_kind:
                steps.append((LOG, (None, 3, None, 7), 0))
            else:
                steps.extend([(0xfe3f4528, (0x1b690, record+4, 4), self.copy),
                              (0xfe43af4c, (0x1b678,), 0)])
            steps.extend([(STAGE, (PM_TASK, self.manager_addr, 5, owner, key), 0),
                          (LOG, (None, 3, None, key, None), 0)])
        with self.allow((0xfe0f03a0, 0xfe0f03fc), (0xfe0f0590, 0xfe0f08dc)):
            self.call(0xfe34d715, (self.manager_addr, key, 1), self.machine_addr, *steps, limit=10000)
        v.require(self.load(record+12) == len(nodes) and self.notified == list(reversed(nodes))
                  and self.acks == [(self.manager_addr, 5, owner, key)]*len(nodes),
                  "walk order or acknowledgement owner")
        for i, args in enumerate(self.acks, 1):
            remaining = len(nodes)-i
            log = (LOG, (None, 3, None, key, self.load(owner+4)), 0)
            tail = [] if remaining else [(0xfe52a552, (1,), 0)]
            self.call(0xfe465ab9, args, self.machine_addr, log, *tail)
            v.require(self.load(record+12) == remaining
                      and self.load(self.manager_addr+28) == (key if remaining else 0xffffffff),
                      "pending property retirement")
        v.require(self.load(SEQ+32) == before and self.load(0x4914) == self.token
                  and not self.posts and self.load(Q+16) == 10,
                  "property delivery changed the startup or shutdown owner")


class Single(Clients, NativeQueue):
    def advance(self, index, services):
        if index == 2 and not getattr(self, "follow_stage_two", False):
            raise Measured
        super().advance(index, services)


class Repeated(Clients, StageOwner):
    interleave = LOCK

    def advance(self, index, services):
        if index == 1:
            # The overlap fixture left two prior serial records in order.
            for slot, kind in enumerate((14-self.event_kind, self.event_kind), 1):
                packet = self.buffer+20*slot
                service = 0xfe34f0c4 if kind else 0xfe34d8b2
                self.call(0xfe465ab9, (self.manager_addr, 10, packet, 20), self.machine_addr,
                          (service, (self.manager_addr, 0, 0), 0), *LOCK_STEPS)
                v.require(self.load(self.manager_addr+24) == 2-slot, "notice drain")
        super().advance(index, services)

    def check_completions(self):
        self.checking = True
        self.submitted = []
        extra = self.packets[4:]
        # V34 checks the original four clients. Keep the two later packets
        # for the same manager to consume after that checkpoint.
        self.packets = self.packets[:4]
        self.register_subscriber()
        self.packets.extend(extra)
        self.check_file()
        self.rendezvous()
        v.require(self.load(SEQ+32) == 0xc00 and not self.submitted, "duplicate advanced")
        self.add_clients(extra)
        self.probe_delivery()

    again = False

    def observe(self, cpu, pc, size, event):
        # V34's publication checks are specific to the shutdown subscriber.
        if not self.again:
            super().observe(cpu, pc, size, event)

    def add_clients(self, packets):
        def get_value(ident, dst, length):
            self.store(dst, PM+0x900)
            self.store(length, 4)
            return 0

        self.again = True
        saved = self.load(0x4914)
        for packet, count, slot in zip(packets, (11, 4), (0x4528, 0x451c)):
            old = self.load(slot)
            steps = list(INNER)
            for i in range(count):
                key = self.load(packet+16+i*4)
                if key < 0x80000000:
                    steps.extend([(0xfe46a386, (key, None, None), get_value),
                                  (self.load(packet) & ~1, (key, 0, PM+0x900, 4), 0)])
            with self.allow(*HEAP):
                self.call(0xfe465ab9, (self.manager_addr, 3, packet, 16+count*4),
                          self.machine_addr, *steps, (FREE, (packet,), 0), limit=20000)
            token = self.load(slot)
            v.require(token != old and self.load(token) == count and self.load(0x4914) == saved,
                      "new subscriber or power token")
            for i in range(count):
                key = self.load(packet+16+i*4)
                v.require((old+12+i*12, old) in self.nodes[key], "missing earlier subscription")
                self.nodes[key].insert(0, (token+12+i*12, token))
        for key, nodes in self.nodes.items():
            head = self.load(nodes[0][0]+4)
            self.call(0xfe34d5e7, (key,), head-28)
            ring = [head] + [node for node, _ in nodes]
            for i, node in enumerate(ring):
                v.require(self.load(node) == ring[(i+1) % len(ring)] and
                          self.load(node+4) == ring[i-1], "repeated list links")
            for node, owner in nodes:
                v.require(self.load(node+8) == owner, "wrong subscriber token")
        v.require(len(self.nodes) == 52 and sum(map(len, self.nodes.values())) == 73,
                  "missing repeated registration")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    posted = late = duplicates = file_calls = messages = replies = 0
    for base, when in product((Single, Repeated), ("early", "between", "late")):
        class Probe(base):
            timing = when

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(r.received == ([0, 1, 1] if base is Repeated else [0, 1])
                          and r.repeating == (base is Repeated) and len(r.acks) == 1+r.repeating,
                          "incomplete dispatch")
                posted += r.posts == [2]
                late += not r.repeating and r.load(SEQ+32) == 0x80
                duplicates += r.repeating and r.load(SEQ+32) == 0xc00
                file_calls += len(r.completions)
                messages += len(r.file_history)
                replies += len(r.acks)
            else:
                raise AssertionError("missing worker observation")
        print("PASS:", base.__name__, when, "16 starts")
    v.require((posted, late, duplicates, file_calls, messages, replies)
              == (32, 16, 48, 160, 384, 144), "worker matrix")
    print("PASS: 96 starts, 384 file messages, 160 callbacks, 144 property acknowledgements")
    print("PASS: 32 posted stage two, 16 retained 0x80, 48 retained 0xc00")
    print("LIMIT: selected defaults, modeled device services, scheduled FIFO delivery and overlap.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
