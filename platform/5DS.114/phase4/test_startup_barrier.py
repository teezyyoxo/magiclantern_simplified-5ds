# SPDX-License-Identifier: GPL-2.0-or-later
"""V44. Follow stage two through both constructor and queued completions."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_services import REGS
from test_startup_clients import COMPLETE, FLAGS, LOCK_STEPS, LOG, PM, PM_TASK, Q, SEQ, STAGE, Single
from test_startup_queue import PNG, bundle, expected_pixels, neutral, snapshot, stock, v, verify_v33
from test_startup_services import COPY

# Modeled object allocations and service handles. The sequencer, constructors
# and dispatched worker all use one replay instance.
A, B, MACHINES, DRIVER, RECORD = (PM+x for x in (0xa00, 0xb00, 0xc00, 0xd00, 0xe00))
SUBMIT = 0xfe4644fe
AFTER_FIRST = 0xfe0f0b3e
CODE = [(0xfe0f0aea, 0xfe0f0b90), (0xfe0f99be, 0xfe0f99ea),
        (0xfe1829a8, 0xfe182ba6), (0xfe129f5c, 0xfe12a00c),
        (0xfe1ab570, 0xfe1ab5b6), (0xfe1ab63a, 0xfe1ab76e)]
MATCH = [(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK_STEPS]


class Pending(Exception):
    """A stage-two client has not completed."""


class Barrier(Single):
    follow_stage_two = True
    delivery_two = "after"

    def registration(self, packet, count):
        return [(0xfe3f4510, (16+4*count,), packet),
                (COPY, (packet+16, None, 4*count), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 3, packet, 16+4*count), 0)]

    def services_two(self):
        steps = [(LOG, (0x8b, 3), 0), (0xfe3f4278, (0x1800, 0, 0, 0, 0), 0),
                 (0xfe0f5b54, (), 0), (0xfe0f5b66, (), 0), (0xfe17df76, (0xc3, 15, 0, 0), 0),
                 (LOG, (0x91, 3), 0), (COPY, (None, 0xfe9da5d4, 44), self.copy),
                 (0xfe3f43f0, (84,), 0 if self.no400 else A)]
        if not self.no400:
            steps.extend((0x10ea, (32,), MACHINES+32*i) for i in range(3))
            steps.extend([(0xfe4643fc, (self.load(0xfe9da5d0), 13, 0, 100, 100), 0x160),
                          (0xfe12a0fc, (13,), 0), (0xfe3e82a0, (), 0), (0xfe3e85cc, (1,), 0)])
            for event in (14, 3, 15, 5, 6, 1, 4, 8, 9, 10, 17, 18, 19, 21):
                steps.append((0xfe2afa02, (event, 0x93), 0))
            steps.extend([(0xfe18c264, (0xfe1823cd, 0), 0),
                          *self.registration(RECORD, 11),
                          (SUBMIT, (0x160, A, 0, COMPLETE, 0x400), 0)])
        steps.extend([(0xfe0fa30c, (0xef, 13, 0, 0), 0),
                      (COPY, (None, 0xfe742a4c, 20), self.copy),
                      (0xfe3f4510, (40,), 0 if self.no800 else B)])
        if self.no800:
            steps.append((LOG, (0x8b, 6, None, 5), 0))
        else:
            steps.extend([(0xfe187d88, (), 0x164),
                          (0xfe4643fc, (self.load(0xfe742a48), 21, 0, 100, 100), 0x162),
                          *MATCH, *self.registration(RECORD+64, 5),
                          (SUBMIT, (0x162, B, 0, 0, 0), 0)])
        return [*steps, (0xfe12a7f2, (0x95, 22, 0, 0), 0), (0xfe17f92c, (20,), 0)]

    def step(self, cpu, pc, size, data):
        if getattr(self, "tracing", False):
            if pc == SUBMIT:
                args = tuple(cpu.reg_read(r) for r in REGS[1:])
                args += (self.load(cpu.reg_read(UC_ARM_REG_SP)),)
                self.messages.append(args)
            if pc == COMPLETE-1:
                self.calls_two.append((cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(UC_ARM_REG_R0),
                                       self.load(SEQ+32)))
        super().step(cpu, pc, size, data)

    def deliver(self):
        v.require(self.messages[0] == (A, 0, COMPLETE, 0x400)
                  and self.load(A+12) == MACHINES and self.load(MACHINES+28) == 0,
                  "worker input")
        services = [(LOG, (0x93, 3), 0), (0xfe46480a, (0x93, 0x94), DRIVER),
                    (0xfe410cc6, (), 0), (0xfe218070, (), 0), (0xfe3ac1d2, (1,), 0),
                    (0xfe1ba992, (0,), 0), (0xfe18c1e8, (0xfe1ab619, 0), 0)]
        for addr in (0xfe21ceda, 0xfe2115c0, 0xfe1b0a62, 0xfe211bec, 0xfe211ca0,
                     0xfe1b0b4c, 0xfe18c064, 0xfe211734):
            services.append((addr, (), 0))
        services.append((0xfe3f43f8, (None, 0), 0x166))

        def value(key, dst, length):
            self.store(dst, DRIVER)
            self.store(length, 4)
            return 0

        for key in (2, 4, 0x1010073, 0x30002, 0x30032):
            services.append((0xfe46a386, (key, None, None), value))
        services.extend([(0xfe23ab58, (DRIVER, DRIVER, DRIVER), 0),
                         (0xfe3f43d8, (None, 0), 0x168), (0xfe3f43d8, (None, 0), 0x16a),
                         (0xfe414578, (0, 0, 0), 0), *MATCH])
        for entry in (0xfe1ab607, 0xfe1ab5fd, 0xfe1ab5db):
            services.append((0xfe46587a, (None, entry), 0))
        # Deliver exactly the first submitted message via the registered worker.
        self.call(0xfe1829a9, self.messages[0], 0, *services, limit=5000)
        v.require(self.load(MACHINES+28) == 1, "worker state")

    def advance(self, index, services):
        if index == 2:
            self.no400 = self.delivery_two in ("no400", "neither")
            self.no800 = self.delivery_two in ("no800", "neither")
            self.tracing = True
            self.messages, self.calls_two = [], []
            self.cpu.mem_map(0xc000, 4096)
            self.code.extend(CODE)
            # The caller's existing logging context and the non-startup
            # device services are supplied by this fixture.
            self.store(0x499c, DRIVER)
            self.store(DRIVER+20, 0x91)
            services = self.services_two()
        super().advance(index, services)

    def run_stage(self, start):
        if self.delivery_two == "before" and self.received == [0, 1]:
            cpu = self.cpu
            cpu.emu_start(start, AFTER_FIRST, count=5000)
            v.require(cpu.reg_read(UC_ARM_REG_PC) == AFTER_FIRST and self.load(SEQ+32) == 0xc00
                      and not self.load(0x49dc), "second client already active")
            saved, pending = cpu.context_save(), self.pending
            self.deliver()
            v.require(self.load(SEQ+32) == 0x800 and not self.posts, "premature post")
            cpu.context_restore(saved)
            self.pending = pending
            start = AFTER_FIRST | 1
        super().run_stage(start)

    def signal(self, mask):
        if mask != 0xc00:
            return super().signal(mask)
        # The old fixture supplied one combined completion. Here only the
        # two actual call sites may touch the mask.
        if self.delivery_two in ("after", "no800"):
            v.require(self.load(SEQ+32) == (0xc00 if self.no800 else 0x400) and not self.posts,
                      "unexpected work before delivery")
            self.deliver()
        self.tracing = False
        expected, calls = [], []
        if not self.no400:
            expected.append((A, 0, COMPLETE, 0x400))
            if self.delivery_two != "held":
                calls.append((0xfe1ab751, 0x400))
        if not self.no800:
            expected.append((B, 0, 0, 0))
            calls.insert(int(self.delivery_two == "before"), (0xfe129fdd, 0x800))
        pending = 0xc00
        history = []
        for addr, bit in calls:
            history.append((addr, bit, pending))
            pending ^= bit
        v.require(self.messages == expected and self.calls_two == history
                  and self.load(0x5fe0) == (0 if self.no400 else A)
                  and self.load(0x49dc) == (0 if self.no800 else B)
                  and self.load(SEQ+28) == 3 and self.load(SEQ+32) == pending,
                  "stage-two callback and object history")
        if pending:
            v.require(self.sent == [0, 1, 2] and not self.posts and self.load(Q+16) == 10,
                      "stage three posted early")
            raise Pending
        v.require(self.sent == [0, 1, 2, 3] and self.posts == [3]
                  and self.load(Q+16) == 0x1000a, "stage-three delivery")


ORDERS = ("early", "between")
CASES = ("before", "after", "held", "no400", "no800", "neither")


def check_frames(dest):
    names = {f"v44-{heap}-{order}-{case}.png" for heap in ("nested", "fallback")
             for order in ORDERS for case in ("before", "after")}
    v.require({p.name for p in dest.iterdir()} == names, "V44 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    counts = {0: 0, 0x400: 0, 0x800: 0, 0xc00: 0}
    for order, name in product(ORDERS, CASES):
        class Probe(Barrier):
            timing, delivery_two = order, name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Pending:
                pending = {"held": 0x400, "no400": 0x400, "no800": 0x800, "neither": 0xc00}
                v.require(r.load(SEQ+32) == pending[name], "wrong remaining bits")
                counts[pending[name]] += 1
            else:
                v.require(name in ("before", "after"), "missing stage-two wait")
                r.finish_start(pixels)
                counts[0] += 1
                if dest and not thumb and ten and kind == 14:
                    heap = "nested" if pool else "fallback"
                    snapshot(r, pixels, dest, f"{heap}-{order}-{name}", "v44")
        print("PASS:", order, name, "16 starts")
    if dest:
        check_frames(dest)
    v.require(counts == {0: 64, 0x400: 64, 0x800: 32, 0xc00: 32}, "stage-two coverage")
    print("PASS: 192 starts, 64 stage-three posts and corresponding final menu checks")
    print("PASS: 64 pending 0x400, 32 pending 0x800, 32 pending 0xc00")
    print("LIMIT: modeled services, allocations and delivery times. No physical startup.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
