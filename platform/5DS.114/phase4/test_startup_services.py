# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 startup sequencer, file service creation and GUI queue production."""
from collections import deque
from itertools import permutations
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

import test_v10
from test_early_shutdown import Early
from test_first_display import STAGES, Waiting
from test_gui_start import CONTROL, QUEUE
from test_services import STACK, STOP
from test_v10 import GUI, LOG, READY, RW, words
from test_v12 import LOCK
from test_v13 import CTRL, FM, FM_TASK, PM, PM_TASK, POST, RECV, STAGE
from test_v18 import SCHEDULES, bundle, expected_pixels, neutral, snapshot, stock, v
import verify_v19 as profile

SEQ, INBOX = CONTROL, 0x142
TABLE, COMPLETE = 0x4594, 0xfe0f15bd
PACKET = SEQ + 0x400
POWER = PACKET + 0x300
COPY, ALLOC = 0xfe3f44e8, 0xfe3f4510


class Parked(Exception):
    """Bounded replay stop before the GUI producer runs."""


class Ordered(Early):
    manager_addr = PM
    stage_top = STACK
    stage_resume = RECV
    power_packet = POWER
    order = (0x80, 0x2000, 0x100000)
    missing = None

    def queue_steps(self, service, args, result):
        """Service boundaries for the startup sequencer only."""
        return [(service, args, result)]

    def call(self, name, args, expected, *calls, **options):
        if name != 0xfe12b23d:
            return super().call(name, args, expected, *calls, **options)
        # Run the real caller of the GUI producer, including its arguments.
        self.startup_sequence(calls)

    def frame(self, *args, **kwargs):
        after = kwargs["after"]
        i = after.index((0xfe0fcff6, (CONTROL, 0x8000), 0))
        after[i:i+1] = [(LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK]
        return super().frame(*args, **kwargs)

    def zero(self, dst, size):
        self.cpu.mem_write(dst, bytes(size))
        return dst

    def register(self, index, count):
        slot = self.power_packet if index == 3 else PACKET + index * 0x100
        size = 16 + count * 4
        return [(ALLOC, (size,), slot), (COPY, (slot+16, None, count*4), self.copy),
                (STAGE, (PM_TASK, self.manager_addr, 3, slot, size), 0)]

    def file_setup(self):
        # File service object, registration and two startup messages.
        # Device I/O, resource allocation and the worker are simulated.
        def ok(*addresses):
            return [(addr, (), 0) for addr in addresses]

        return [
            (COPY, (None, 0xfe741fc0, 44), self.copy), (LOG, (0x8b, 5), 0),
            *self.register(0, 11), *LOCK,
            *ok(0xfe595570, 0xfe45eea8, 0xfe45ef68, 0xfe27fef8, 0xfe3f44e0, 0xfe3f44d8),
            (COPY, (None, 0xfe745478, 148), self.copy), (LOG, (0x24, 3), 0),
            (0xfe464784, (0x24, 0x2b8), FM), (0xfe3f4518, (FM, 0x2b8), self.zero),
            (0xfe31c408, (), 0x158), (0xfe3f4428, (None, 0x19, 0, 2000, 0xfe5a7dc7), FM_TASK),
            (0xfe3f43f8, (None, 1), 0x156), (0xfe3f43f8, (None, 1), 0x15a),
            (0xfe3f43f8, (None, 0), 0x15c), (0xfe3f4368, (None, 255), 0x15e),
            *ok(0xfe493460), *self.register(1, 37),
            *ok(0xfe3f4970, 0xfe0f15c6, 0xfe0f50e8, 0xfe5abe96, 0xfe5abe96, 0xfe5abe96,
                0xfe5ac2e8, 0xfe5ac352, 0xfe5ac3bc, 0xfe0f1eb4, 0xfe3f4518),
            *self.register(2, 4), (COPY, (None, 0xfe742874, 24), self.copy),
            (0xfe54bb60, (0xfe0f2a09, 0), 0), *self.register(3, 6), *ok(0xfe43f900),
            (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK,
            (STAGE, (FM_TASK, FM, 0, 0, 0), 0),
            (STAGE, (FM_TASK, FM, 2, COMPLETE, 0x2000), 0),
            *ok(0xfe5b9516, 0xfe27f16c, 0xfe50cb72, 0xfe50cb5e, 0xfe50cb72,
                0xfe50cb4a, 0xfe50e8f0, 0xfe1fe94e, 0xfe255d54)]

    def signal(self, mask):
        # External clients deliver their assigned completion bits. Only
        # the original completion handler may cause a stage to be posted.
        pending = self.load(SEQ+32)
        index = self.load(SEQ+28)
        v.require(mask & pending == mask and not self.posts, "bad completion schedule")

        def post(q, word):
            self.posts.append(word)
            return 0

        calls = self.queue_steps(POST, (INBOX, index), post) if mask == pending else []
        self.call(COMPLETE, (mask,), 0, (LOG, (0, 2), 0), (LOG, (0, 3), 0), *LOCK, *calls)
        v.require(self.load(SEQ+32) == pending ^ mask and
                  self.posts == ([index] if mask == pending else []), "premature startup post")

    def run_stage(self, start):
        self.cpu.emu_start(start, STOP, count=5000)

    def advance(self, index, services):
        def receive(q, dest, wait):
            v.require(self.posts == [index], "unexpected startup stage")
            self.store(dest, self.posts.pop())
            return 0

        self.pending = deque([*self.queue_steps(RECV, (INBOX, None, 0), receive), (LOG, (0, 5), 0),
                              *LOCK, *services])
        cpu = self.cpu
        if index:
            cpu.context_restore(self.stage_context)
            cpu.mem_write(self.stage_top-4096, self.stage_stack)
            start = self.stage_resume
        else:
            cpu.reg_write(UC_ARM_REG_SP, self.stage_top)
            cpu.reg_write(UC_ARM_REG_R0, SEQ)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            start = 0xfe0fce89
        self.stop_at = RECV
        self.run_stage(start)
        self.stop_at = None
        v.require(cpu.reg_read(UC_ARM_REG_PC) == RECV and not self.pending and
                  self.load(SEQ+28) == index+1, "startup did not block at receive")
        self.stage_context = cpu.context_save()
        self.stage_stack = bytes(cpu.mem_read(self.stage_top-4096, 4096))

    def check_subscription(self):
        v.require(not self.load(0x4914), "unexpected inline subscriber")
        cpu = self.cpu
        v.require(cpu.mem_read(self.power_packet, 16) == words(0xfe0f2c7b, 0, 0xfe0f2a21, 6) and
                  cpu.mem_read(self.power_packet+16, 24) == cpu.mem_read(0xfe742874, 24),
                  "wrong shutdown subscriber")

    def startup_sequence(self, gui):
        cpu = self.cpu
        cpu.mem_map(CTRL, 0x5000, RW)
        # Initialized RAM for both the startup and shutdown tables.
        self.copy(0x451c, 0xfeeaac3c, 0xc0)
        self.copy(0x4908, 0xfeeab028, 0x94)
        if not getattr(self, "real_constructor", False):
            self.store(0x511c, PM)
            self.store(PM+4, PM_TASK)
        self.posts = []
        self.code += [(0xfe0fce88, 0xfe0fcfbe), (0xfe0fcff6, 0xfe0fd098),
                      (0xfe0f08dc, 0xfe0f0aea), (0xfe0f11dc, 0xfe0f1282),
                      (0xfe0f2d3c, 0xfe0f2d74), (0xfe0f2a20, 0xfe0f2a26),
                      (0xfe5a7e04, 0xfe5a7fa4), (0xfe5a7fe8, 0xfe5a8058),
                      (0xfe465c12, 0xfe465c76), (0xfe465a94, 0xfe465ab8)]
        title = self.load(0xfe741e48)
        self.call(0xfe0fcf2d, (0x19, 0x2800, title, TABLE, 6), SEQ,
                  (LOG, (0, 3), 0), (ALLOC, (36,), SEQ),
                  *self.queue_steps(0xfe3f4460, (title, 10), INBOX),
                  (0xfe3f4478, (title, 0x19, 0x2800, 0xfe0fce89, SEQ), 0x140))
        self.store(0x4520, SEQ)
        self.signal(0x110)
        self.advance(0, [(0xfe0efe0c, (0,), 0)])
        self.signal(0x208)
        self.advance(1, self.file_setup())
        v.require(self.load(SEQ+32) == 0x102080 and self.load(0x50b0) == FM and
                  self.load(FM+4) == FM_TASK and self.load(FM+60) == COMPLETE and
                  self.load(FM+64) == 0x80 and self.load(0x4934) == 1, "file service or registration")
        self.check_subscription()
        for bit in self.order:
            if bit != self.missing:
                self.signal(bit)
        if self.missing:
            v.require(not self.posts and self.load(SEQ+32) == self.missing and
                      not self.load(GUI+0x30) and not self.load(READY), "GUI too early")
            raise Parked
        self.advance(2, [(0xfe0f0aea, (0,), 0)])
        self.signal(0xc00)
        self.advance(3, [(0xfe0f0f42, (0,), 0)])
        self.signal(0x4080)
        self.advance(4, [
            (LOG, (0x8b, 3), 0), (0xfe60b13c, (14, 25, COMPLETE, 0x1000), 0),
            (0xfe50ca8e, (), 0), (0xfe5b9684, (), 0), (0xfe417446, (), 0), (0xfe5dfbbc, (), 0),
            (0xfe464784, (0x8b, 0x70800), 0x3200000), (0xfe45e938, (0x3200000, 0x70800), 0),
            (0xfe2d1926, (), 0), (0xfe2d1730, (), 0), (0xfe594fbe, (), 0),
            *gui, (0xfe52aa06, (), 0), (0xfe5712b0, (), 0), *self.register(4, 1)])
        v.require(self.load(SEQ+32) == 0x209000 and self.load(GUI+0x30) == QUEUE and
                  self.load(GUI+12) == 1, "missing initial event")
        # Keep the GUI fixture's own callback-order check independent.
        v.require(self.startup == [0xfe0f15bc] * 7, "startup callback count")
        self.startup.clear()


def main(out, rom_path, dest=None, *, profile=profile):
    if dest:
        neutral()
    data = bundle(out, rom_path, profile)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    for thumb in (False, True):
        mode = "thumb" if thumb else "arm"
        for bit in Ordered.order:
            class Absent(Ordered):
                missing = bit

            try:
                Absent(data, packets, thumb, *SCHEDULES[0])
            except Parked:
                print("LIMIT:", mode, "startup waiting for", hex(bit), "no GUI queue")
            else:
                raise AssertionError("advanced with a missing startup reply")
        for timing in permutations(Ordered.order):
            class Schedule(Ordered):
                order = timing

            r = Schedule(data, packets, thumb, *SCHEDULES[0])
            r.hold = None
            r.start(pixels)
            v.require(r.load(SEQ+32) == 0x201000 and r.load(READY) == 1 and
                      not r.load(0x4914), "unexpected token or startup completion")
            if dest and timing == Ordered.order and not thumb:
                snapshot(r, pixels, dest, "ordered-shoot", profile.TAG)
            print("PASS:", mode, "startup replies", timing, "Shoot, registration queued")
        for hold in STAGES:
            r = Ordered(data, packets, thumb, *SCHEDULES[0])
            r.hold = hold
            try:
                r.start(pixels)
            except Waiting:
                v.require(STAGES[r.index] == hold and r.load(SEQ+32) == 0x209000 and
                          r.load(0x50b0) == FM and not r.load(0x4914),
                          "lost service or unexpected completion")
                if dest and hold == "frame" and not thumb:
                    snapshot(r, test_v10.BACKGROUND, dest, "ordered-wait", profile.TAG)
                print("PASS:", mode, hold, "file object present, token not delivered")
            else:
                raise AssertionError("missed display stop")
    print("LIMIT: modeled property queue and client completions, no real worker timing.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
