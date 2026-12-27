# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114. V16 controls for a recovered display and an unfinished abort."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R2, UC_ARM_REG_R6

from test_abort_lifetime import RetiredRead
from test_gui_start import QUEUE
from test_services import STACK, STOP
from test_v10 import DISPLAY, FREE, GUI, WIN
from test_v12 import LOCK
from test_v13 import RECV
from test_v14 import CLOCK, TIMERS, snapshot
from test_v16 import Held, base, expected_pixels, profile, stock, v


def neutral():
    import test_static
    import test_v10
    import test_v11
    bg = bytes.fromhex("121212ff") * (test_static.W * test_static.H)
    test_static.BACKGROUND = test_v10.BACKGROUND = test_v11.BACKGROUND = bg
    base.Passive.background = bg


class Removed(Exception):
    """Timer removed from the expiry list, callback not yet invoked."""


class Recovery(Held):
    suspended = None

    def step(self, cpu, pc, size, data):
        if pc == 0xfe46da28 and self.case == "removed" and not self.suspended:
            v.require(not self.pending and cpu.reg_read(UC_ARM_REG_R6) == 0xfe0f2a81 and
                      self.load(TIMERS+4) == TIMERS, "timer removal or target")
            self.suspended = cpu.context_save(), bytes(cpu.mem_read(STACK-4096, 4104))
            raise Removed
        super().step(cpu, pc, size, data)

    def display_back(self, pixels, case, waits=20):
        self.case = case
        self.at = waits
        self.scenario = "timeout"
        self.stock_refresh(pixels)
        self.scenario = False
        v.require(self.observed == waits and self.load(GUI+12) == 1 and self.load(WIN)
                  and not self.delivered and not self.writes and self.load(DISPLAY+36) == base.ORIGINAL,
                  "wrong display recovery")
        self.frozen = self.ring()

    def remove_timer(self):
        try:
            self.call(0xfe46d9cb, (10000000,), None, *LOCK)
        except Removed:
            return
        raise AssertionError("timer did not stop at callback")

    def resume_timer(self, *steps):
        context, stack = self.suspended
        self.cpu.context_restore(context)
        self.cpu.mem_write(STACK-4096, stack)
        self.pending.extend(steps)
        self.cpu.emu_start(0xfe46da29, STOP, count=1000)
        v.require(self.cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.pending, "timer exit")

    def receive_abort(self, forward):
        def receive(q, dst, timeout):
            self.store(dst, self.event_ptr)
            return 0
        steps = [(RECV, (QUEUE, None, 0), receive)]
        if forward:
            steps = self.allocator([*steps, (FREE, (WIN,), 0), *self.ctrl_service()])
        self.drive(None, RECV, steps)
        v.require(not self.load(GUI+12) and bool(self.delivered) == forward and
                  bool(self.load(WIN)) != forward and not self.writes and not self.fifo,
                  "wrong abort delivery")

    def timer_after_exit(self):
        def trap(cpu, access, addr, size, value, data):
            v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fd004 and
                      addr == self.seq+4 and size == 4, "unexpected retired read")
            raise RetiredRead
        self.cpu.hook_add(UC_HOOK_MEM_READ, trap, begin=self.seq, end=self.seq+35)
        try:
            self.resume_timer()
        except RetiredRead:
            v.require(len(self.writes) == 2 and not self.fifo, "duplicate transfer")
            print("LIMIT: V16 unlinked timer reached released state at FE0FD004")
            return
        raise AssertionError("no late timer read")


def run(out, rom_path, dest=None):
    if dest:
        neutral()
    rom, core, symbols, _, _ = base.bundle(out, rom_path, profile)
    pixels = expected_pixels(core, symbols)
    packets = stock(rom)
    for case in ("pending", "removed", "before"):
        r = Recovery(rom, core, symbols, packets)
        r.start(pixels)
        r.prepare(rom, True)
        r.use_timer = True
        r.overdue_media = case == "pending"
        r.begin()
        if r.overdue_media:
            r.recovery(pixels, case)
            r.cpu.context_restore(r.saved)
            v.require(not r.media and r.load(r.seq+32) == 0x8000 and not r.load(GUI+12)
                      and not r.cpu.reg_read(UC_ARM_REG_R2) and not r.delivered and not r.fifo,
                      "expected indefinite receive after media completion")
            if dest:
                snapshot(r, pixels, dest, "media-control", "v16")
            print("LIMIT: V16 request consumed, media returned, GUI stage pending")
        else:
            if case == "before":
                r.case = "removed"
                r.store(CLOCK, r.load(CLOCK)+400)
                r.remove_timer()
                r.display_back(pixels, "removed")
            else:
                r.display_back(pixels, case)
                r.remove_timer()
            if dest:
                name = "early-control" if case == "before" else "timer-control"
                snapshot(r, pixels, dest, name, "v16")
            r.receive_abort(True)
            r.controller()
            r.finish(window_open=False)
            r.timer_after_exit()


if __name__ == "__main__":
    run(*(Path(arg) for arg in sys.argv[1:]))
