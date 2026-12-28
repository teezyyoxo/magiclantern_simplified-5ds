# SPDX-License-Identifier: GPL-2.0-or-later
"""V35. Run the 5DS.114 startup queue in the V34 heap and GUI replay."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP)

from test_dispatch import CURRENT
from test_gui_kernel import RECEIVE
from test_post import IRQ, KERNEL, SWITCH, mask
from test_startup_heap import (FLAGS, LostPost, PNG, POST, RW, SEQ, StartupHeap, bundle,
                               expected_pixels, neutral, snapshot, stock, v, verify_v33, words)
from test_v13 import RECV

CREATE, HANDLE = 0xfe3f4460, 0x20002
Q, BUFFER, RUN, OWNER, POSTER = (0x310000 + i*0x100 for i in range(5))
PRIORITY = 0x19
NATIVE = [
    (0x2f84, 0x2fea), (0x1b88, 0x1b8c), (0x80002232, 0x800022aa),
    (0x80005320, 0x800053f8), (0x800055e8, 0x80005674), (0x80000960, 0x8000099c),
    (0x80002688, 0x800026c4), *KERNEL[1:], *RECEIVE,
]


class PressureStop(Exception):
    """Do not feed synthetic backlog words into the sequencer."""


class NativeQueue(StartupHeap):
    rejection = 13
    stage_top = 0x314000
    backlog = 0
    priority = None
    handoff = False
    switched = False

    def set_ready(self, task, priority):
        row = RUN+8*priority
        self.cpu.mem_write(row, words(task, task))
        self.store(task+8, priority)
        self.store(task+48, task)
        return row

    def startup_sequence(self, gui):
        # A single free queue slot with a zero generation. DryOS issues
        # the handle, initializes the object and advances its own cursors.
        cpu = self.cpu
        cpu.mem_map(Q, self.stage_top-Q, RW)
        cpu.mem_map(0xb000, 4096, RW)
        for addr in (0x44d0, 0xbcd0, 0x4640, 0x465c, 0x4660):
            self.copy(addr, 0xfeeaa720+addr-0x4000, 4)
            v.require(not self.load(addr), "unexpected startup global")
        self.store(0x46bc, 1)
        cpu.mem_write(0x5d50, words(Q, Q, Q))
        self.store(Q+40, 0xff)
        self.row = self.set_ready(OWNER, PRIORITY)
        cpu.mem_write(CURRENT, words(OWNER, 0, RUN, self.row, RUN+0x100))
        self.sent, self.received = [], []
        masked = bool(cpu.reg_read(UC_ARM_REG_CPSR) & IRQ)
        mask(self, False)
        with self.allow(*NATIVE):
            super().startup_sequence(gui)
        mask(self, masked)
        cpu.mem_unmap(0xb000, 4096)
        v.require(self.sent == self.received == list(range(5)) and not self.posts and
                  self.load(Q+16) == 10 and self.load(Q+24) == (5-self.handoff)*0x10001,
                  "wrong stage history")

    def queue_steps(self, service, args, result):
        # Replace only the queue's storage allocator. Do not call the
        # inherited Python post/receive callbacks or return a supplied status.
        if service == CREATE:
            return [(0x1b90, (40,), BUFFER)]
        if service == RECV:
            self.stage_resume = RECV
            if self.handoff and self.received == [0]:
                # The sender wrote directly to the blocked task's stack.
                self.stage_stack = bytes(self.cpu.mem_read(self.stage_top-4096, 4096))
                self.stage_resume = self.resume_pc
                self.store(CURRENT, OWNER)
                self.store(CURRENT+12, self.row)
        return []

    def step(self, cpu, pc, size, data):
        if pc == RECV and cpu.reg_read(UC_ARM_REG_R0) == HANDLE and self.stop_at != RECV:
            return
        if pc == CREATE and cpu.reg_read(UC_ARM_REG_LR) == 0xfe0fcf61:
            v.require(cpu.reg_read(UC_ARM_REG_R1) == 10, "wrong queue request")
            return
        if pc == 0xfe0fcf60:
            v.require(cpu.reg_read(UC_ARM_REG_R0) == HANDLE and self.load(Q+8) == self.load(0xfe741e48)
                      and cpu.mem_read(Q+12, 16) == words(0, 10, BUFFER, 0)
                      and not self.load(0x5d54) and self.load(0x465c) == 1, "queue creation")
        if pc == POST and cpu.reg_read(UC_ARM_REG_R0) == HANDLE:
            if cpu.reg_read(UC_ARM_REG_LR) == 0xfe0fd067:
                index = cpu.reg_read(UC_ARM_REG_R1)
                v.require(index == len(self.sent) == self.load(SEQ+28) and not self.load(SEQ+32)
                          and self.load(Q+16) == 10+(self.backlog << 16 if index == 1 else 0)
                          and not self.posts, "unexpected occupancy at stage post")
                self.sent.append(index)
            return
        if pc == 0x800054da and self.handoff:
            v.require(self.load(self.destination) == 1 and self.sent == [0, 1] and
                      not self.posts and not self.load(0x5118), "early handoff")
            self.posts.append(1)
        if pc == 0xfe0fd066:
            index = self.sent[-1]
            full = index == 1 and self.backlog == 10
            depth = min(self.backlog+1, 10) if index == 1 else 1
            if index == 1 and self.handoff:
                depth = 0
                v.require(not self.load(Q+12) and self.load(self.row) == OWNER and
                          self.switched == (self.priority > PRIORITY), "wrong wake or switch")
            v.require(cpu.reg_read(UC_ARM_REG_R0) == (13 if full else 0) and
                      self.load(Q+16) == 10+(depth << 16), "wrong native post result")
            if depth and not full:
                # Observer only. The worker reads its word from the ROM queue.
                self.posts.append(index)
        if pc == 0xfe0fce98:
            index = self.load(cpu.reg_read(UC_ARM_REG_SP)+4)
            v.require(not cpu.reg_read(UC_ARM_REG_R0) and self.posts == [index] and
                      index == len(self.received) and self.load(Q+16) == 10, "stage delivery")
            self.received.append(self.posts.pop())
        super().step(cpu, pc, size, data)

    def run_notifier(self):
        cpu = self.cpu
        if not self.handoff or self.priority < PRIORITY:
            super().run_notifier()
            v.require(cpu.reg_read(UC_ARM_REG_R0) == (self.rejection if self.backlog == 10 else 0),
                      "unexpected callback result")
            return
        cpu.emu_start(0xfe465d3f, SWITCH, count=1000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == SWITCH and not self.pending
                  and cpu.reg_read(UC_ARM_REG_R0) == OWNER+80 and self.load(CURRENT) == OWNER
                  and not self.load(0x5118) and self.load(self.destination) == 1,
                  "missing preemption inside post")
        self.switched = True
        # DryOS selected the sequencer. Model the stack swaps and allow
        # the worker to register all clients before returning to the sender.
        self.preempt_notifier()
        self.store(CURRENT, POSTER)
        cpu.emu_start(cpu.reg_read(UC_ARM_REG_LR), 0xfe465d7a, count=1000)
        v.require(not cpu.reg_read(UC_ARM_REG_R0), "post failed after switch")

    def wait_for_stage(self):
        cpu = self.cpu
        caller = cpu.context_save()
        cpu.context_restore(self.stage_context)
        self.destination = cpu.reg_read(UC_ARM_REG_R1)
        v.require(self.stage_top-4096 <= self.destination < self.stage_top and
                  cpu.reg_read(UC_ARM_REG_R0) == HANDLE, "wrong saved wait")
        # A lower-priority runnable task lets the receiver block. Vary
        # the active sender's priority only after DryOS selected it.
        row = self.set_ready(POSTER, PRIORITY+1)
        self.stop_at = None
        cpu.emu_start(RECV, SWITCH, count=1000)
        self.resume_pc = cpu.reg_read(UC_ARM_REG_LR)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == SWITCH and self.resume_pc == 0x80005659
                  and self.load(CURRENT) == POSTER and self.load(Q) == OWNER and
                  self.load(Q+12) == 1 and not self.load(self.row) and
                  self.load(self.load(OWNER+24)) == self.destination, "receiver did not block")
        self.stage_context = cpu.context_save()
        cpu.context_restore(caller)
        cpu.mem_write(row, bytes(8))
        self.store(CURRENT+12, self.set_ready(POSTER, self.priority))
        self.handoff = True

    def extra_notice(self, kind, slot):
        super().extra_notice(kind, slot)
        if slot == 0 and self.priority is not None:
            self.wait_for_stage()
        if slot == 0 and self.backlog:
            for word in range(self.backlog):
                self.call(POST, (HANDLE, 0x100+word), 0)

    def drain_notice(self, kind, slot):
        super().drain_notice(kind, slot)
        if slot == 1 and self.backlog:
            v.require(self.load(Q+16) == 0xa000a and self.load(0x5118) == 1, "expected full queue")
            expected = [0x100+i for i in range(self.backlog)]
            if self.backlog == 9:
                expected.append(1)
            for word in expected:
                self.call(RECV, (HANDLE, BUFFER+64, 0), 0)
                v.require(self.load(BUFFER+64) == word, "overwritten queue word")
            v.require(self.load(Q+16) == 10 and self.load(Q+24) == 0x10001, "ring wrap")
            if self.backlog == 9:
                raise PressureStop
        if slot == 3 and self.backlog == 10:
            v.require(self.sent == [0, 1] and self.received == [0] and
                      self.load(Q+16) == 10, "retry after capacity returned")


ORDERS = (("first", False), ("first", True), ("last", False), ("last", True), ("preempt", False))
SENDERS = {0x14: "sender-first", 0x1a: "receiver-first"}


def check_frames(dest):
    names = {f"v35-{heap}-{timing}.png" for heap in ("nested", "fallback")
             for timing in ("first-before", "first-after", "last-before", "last-after",
                            "preempt-before", *SENDERS.values())}
    v.require({p.name for p in dest.iterdir()} == names, "V35 capture set")
    for name in names:
        v.require(sha256((dest/name).read_bytes()).hexdigest() == PNG, "changed frame " + name)


def main(out, rom, dest=None):
    if dest:
        v.require(not dest.exists(), "choose a fresh capture directory")
        neutral()
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    buffered = direct = near = full = 0
    for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
        heap = "nested" if pool else "fallback"
        capture = dest and not thumb and ten and kind == 14
        for order, late in ORDERS:
            r = NativeQueue(data, packets, thumb, pool, ten, kind, order, late)
            r.finish_start(pixels)
            buffered += 1
            if capture:
                timing = order + ("-after" if late else "-before")
                snapshot(r, pixels, dest, f"{heap}-{timing}", "v35")
        for level, timing in SENDERS.items():
            class Waiting(NativeQueue):
                priority = level

            r = Waiting(data, packets, thumb, pool, ten, kind, "last")
            r.finish_start(pixels)
            v.require(r.handoff and r.sent_late == r.switched == (level > PRIORITY),
                      "wrong dispatch timing")
            direct += 1
            if capture:
                snapshot(r, pixels, dest, f"{heap}-{timing}", "v35")
        for count in (9, 10):
            class Pressure(NativeQueue):
                backlog = count

            try:
                Pressure(data, packets, thumb, pool, ten, kind, "rejected" if count == 10 else "last")
            except PressureStop:
                v.require(count == 9, "accepted at capacity")
                near += 1
            except LostPost:
                v.require(count == 10, "rejected before capacity")
                full += 1
            else:
                raise AssertionError("unexpected stage dispatch under pressure")
        print("PASS:", heap, thumb, ten, kind, "buffered, direct and pressure controls")
    if dest:
        check_frames(dest)
    v.require((buffered, direct, near, full) == (80, 32, 16, 16), "incomplete queue matrix")
    print("PASS: 80 buffered, 32 direct, 16 accepted at nine, 16 rejected at ten with no retry")
    print("LIMIT: synthetic tasks, availability, priority, backlog and switching. No hardware test.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
