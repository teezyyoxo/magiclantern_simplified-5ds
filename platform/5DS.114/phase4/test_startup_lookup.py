# SPDX-License-Identifier: GPL-2.0-or-later
"""V46. Use the stock property lookup and follow an out-of-range count."""
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_SP

from test_services import REGS

from test_startup_barrier import PM_TASK
from test_startup_defaults import (COMPLETE, FLAGS, FM, FM_TASK, GIVE, KEY, LOG, LOG3, MATCH, SEQ,
                                   SET, STAGE, SYNC, TAKE, VALUE, Defaults, Measured, bundle,
                                   expected_pixels, stock, v, verify_v33)
from test_startup_heap import FREE
from test_startup_queue import RW, words

READ, SUBSCRIBER, WORK = 0xfe46a386, 0xfe5a7d28, 0xfe465ab9
HEAD, PROVIDER, PAGE, CHANGE = 0x5168, 0x350000, 0x351000, 0x353000
COUNT = PAGE+0x590
LOOKUP = [(READ+2, 0xfe46a41e), (0xfe46963c, 0xfe469734), (0xfe469e08, 0xfe469e0c),
          (0xfe46d602, 0xfe46d65a)]


class Lookup(Defaults):
    scenario = "stored"
    changing = False
    fixing = False
    slot = 15

    def initial_messages(self):
        super().initial_messages()
        # The descriptor and lock are supplied. Each run reads just one
        # candidate record into Unicorn RAM. Never modify or export the ROM.
        self.cpu.mem_map(PROVIDER, 0x4000, RW)
        self.store(0x5164, 0x196)
        self.store(HEAD+4, PROVIDER+40)
        self.store(PROVIDER+44, HEAD)
        self.store(PROVIDER+48, 1)
        self.store(PROVIDER+52, 0x2000000)
        self.store(PROVIDER+24, PAGE)
        self.copy(PAGE, 0xfff80000+0x2000*self.slot, 0x2000)
        v.require(self.load(PAGE+4) == 0x1264 and self.load(PAGE+8) == 0x2000000
                  and self.load(COUNT-8) == KEY and self.load(COUNT-4) == 12 and self.load(COUNT) <= 9999,
                  "property record shape or count range")
        self.correct = self.scenario in ("prompt", "queued", "declined")
        if self.correct:
            self.store(COUNT, 10000)
        self.keys = [self.load(0xfe745478+4*i) for i in range(37)]
        self.keys = [k for k in self.keys if k < 0x80000000]
        self.reads, self.handled, self.requests, self.replies = {}, [], [], []
        self.code.extend(LOOKUP + [(0xfe31c7aa, 0xfe31c80c)])
        # Key 2 belongs to a different group. Verify that this provider
        # cannot serve it, then retain the V34 stand-in for that one key.
        with self.allow((READ, READ+2)):
            self.call(READ | 1, (2, CHANGE, CHANGE+4), 1, (LOG, (2, 6), 0))

    def step(self, cpu, pc, size, data):
        if pc == STAGE and self.changing and cpu.reg_read(REGS[0]) == PM_TASK:
            self.requests.append(tuple(cpu.reg_read(r) for r in REGS[1:])+(self.load(cpu.reg_read(UC_ARM_REG_SP)),))
        if self.fixing:
            if pc == READ:
                v.require(cpu.reg_read(REGS[0]) == KEY, "correction lookup")
                return
            if pc == SUBSCRIBER:
                self.replies.append(tuple(cpu.reg_read(r) for r in REGS))
                return
        if pc == READ and len(self.pending) >= 2 and self.pending[0][0] == pc and self.pending[1][0] == SUBSCRIBER:
            if cpu.reg_read(REGS[0]) != 2:
                self.pending.popleft()
                return
        if pc == SUBSCRIBER and cpu.reg_read(REGS[2]) != VALUE:
            key, owner, ptr, length = (cpu.reg_read(r) for r in REGS)
            addr, args, _ = self.pending.popleft()
            v.require(addr == pc and args == (key, FM, VALUE, 4) and owner == FM
                      and PAGE+8 <= ptr < ptr+length <= PAGE+0x1264
                      and self.load(ptr-8) == key and self.load(ptr-4) == length+8
                      and length == {SYNC: 16, 0x205001d: 48}.get(key, 4), "lookup delivery")
            self.reads[key] = ptr
            self.defaults.append(key)
            if key == SYNC:
                self.pending.extendleft(reversed([LOG3, (0xfe46ebce, (FM+0x70, ptr), 0)]))
            else:
                self.pending.appendleft((STAGE, (FM_TASK, FM, 1, key, ptr), 0))
            return
        super().step(cpu, pc, size, data)

    def call(self, name, args, expected, *calls, **opts):
        if name == WORK and args[1] == 3:
            opts["limit"] = 300000
        super().call(name, args, expected, *calls, **opts)

    def previous_clients(self):
        if self.nodes:
            return
        super().previous_clients()
        if self.scenario == "prompt":
            # Pause before initialize. Consume the original defaults but
            # leave the newly posted reply in the FIFO for normal dispatch.
            # Stage one still has the V34 heap enabled. Use the same
            # separate change buffer as in the other schedules.
            original = self.code
            self.code = [region for region in original if region != (0xfe3f4510, 0xfe3f4514)]
            try:
                with self.allow((0xfe4661f4, 0xfe466226)):
                    for _ in range(22):
                        self.dispatch_file()
            finally:
                self.code = original
            v.require(list(self.file_queue) == [(FM, 1, KEY, COUNT)], "prompt reply order")

    def apply_change(self):
        v.require(self.requests == [(self.manager_addr, 6, CHANGE, 16)]
                  and self.cpu.mem_read(CHANGE, 16) == words(1, KEY, 4, 0), "correction packet")
        record = self.load(self.nodes[KEY][0][0]+4)-28
        v.require(not self.load(record+24), "unexpected external count owner")
        declined = self.scenario == "declined"
        steps = [(0xfe3f44e0, (0x196, 0), int(declined))]
        if not declined:
            steps.extend([(0xfe3f4528, (COUNT, CHANGE+12, 4), self.copy), (LOG, (2, 3), 0),
                          (0xfe3f4480, (0x196,), 0), (STAGE, (FM_TASK, FM, 1, KEY, COUNT), 0)])
        self.fixing = True
        with self.allow((0xfe350274, 0xfe3503d2), (0xfe34fad8, 0xfe34fb02), (0xfe46a5bc, 0xfe46a6aa)):
            self.call(WORK, self.requests[0], self.machine_addr, *steps, (FREE, (CHANGE,), 0), limit=20000)
        self.fixing = False
        v.require(self.load(COUNT) == (10000 if declined else 0) and self.load(PROVIDER+36) == int(not declined)
                  and self.replies == ([] if declined else [(KEY, FM, COUNT, 4)]), "write or republication")

    def dispatch_file(self):
        self.handled.append(self.file_queue[0])
        if self.timing == "late" and self.file_queue[0][1:3] == (1, 0x2040001):
            args = self.file_queue.popleft()
            # The mode action can request the same zero after prepare,
            # even for a stored count within the accepted range.
            self.changing = self.in_file = True
            with self.allow((SET, 0xfe465d3e), (0xfe465b5a, 0xfe465b5e)):
                self.call(0xfe5a7dc7, args, self.file, TAKE, LOG3, (LOG, (0x24, 5), 0),
                          (0xfe3f4aea, (1, 0), 0), (0xfe3f4510, (16,), CHANGE),
                          (0xfe3f4528, (CHANGE+12, FM+0x6c, 4), self.copy),
                          (STAGE, (PM_TASK, self.manager_addr, 6, CHANGE, 16), 0), GIVE)
            self.changing = self.in_file = False
            self.apply_change()
            return
        if self.file_queue[0][1:3] != (1, KEY):
            return super().dispatch_file()
        args = self.file_queue.popleft()
        bad = self.load(args[3]) > 9999
        self.in_file = True
        if bad:
            self.changing = True
            with self.allow((SET, 0xfe465d3e), (0xfe465b5a, 0xfe465b5e)):
                self.call(0xfe5a7dc7, args, self.file, TAKE, LOG3, (LOG, (0x24, 6), 0),
                          (0xfe3f4510, (16,), CHANGE), (0xfe3f4528, (CHANGE+12, FM+0x6c, 4), self.copy),
                          (STAGE, (PM_TASK, self.manager_addr, 6, CHANGE, 16), 0), GIVE)
            self.changing = False
        else:
            completion = [] if self.load(self.file+28) else MATCH
            self.call(0xfe5a7dc7, args, self.file, TAKE, LOG3, *completion, GIVE)
            v.require(self.load(FM+0x6c) == self.load(args[3]), "stored count")
        self.in_file = False
        if bad:
            self.apply_change()

    def check_file(self):
        v.require(self.defaults == self.keys and len(self.reads) == 22 and self.reads[KEY] == COUNT,
                  "lookup coverage")
        while self.file_queue:
            self.dispatch_file()
        messages = [(FM, 1, k, self.reads.get(k, VALUE)) for k in self.keys if k != SYNC]
        pair = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        if self.scenario == "prompt":
            messages.append((FM, 1, KEY, COUNT))
        order = pair+messages if self.timing == "late" else messages+pair
        if self.scenario == "queued" or self.timing == "late":
            order.append((FM, 1, KEY, COUNT))
        self.remaining = 0x80 if self.timing == "late" or self.scenario in ("queued", "declined") else 0
        calls = [] if self.remaining else [(0xfe31d1c7, 0x80)]
        calls.append((0xfe31eac9, 0x2000))
        v.require(self.handled == order and self.completions == calls
                  and len(self.requests) == int(self.correct or self.timing == "late")
                  and self.load(SEQ+32) == 0x100000 | self.remaining, "property delivery order")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name, when in (("stored", "early"), ("stored", "late"), ("prompt", "early"),
                       ("queued", "early"), ("declined", "early")):
        wait = when == "late" or name in ("queued", "declined")
        for index, (pool, thumb, ten, kind) in enumerate(product(FLAGS, FLAGS, FLAGS, (0, 14))):
            class Probe(Lookup):
                slot, scenario, timing = index, name, when

            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(wait and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(not wait, "premature startup")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, when, "16 candidate records, 22 stored defaults each")
    v.require((complete, held) == (32, 48), "lookup coverage")
    print("PASS: 80 starts, 32 verified menus and 48 pending 0x80")
    print("LIMIT: supplied provider, key 2, service returns and delivery schedules. No physical storage.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
