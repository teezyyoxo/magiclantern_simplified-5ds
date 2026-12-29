# SPDX-License-Identifier: GPL-2.0-or-later
"""V63. Follow the explicit FileMgr resume through the next complete sampling pass."""
from collections import deque
from gc import collect
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC

from test_startup_file_resume import DRIVE_REG, FM, FQUEUE, ROUTE, SET, TYPES, Resume
from test_startup_resample import AFTER, ARM_TIMER
from test_startup_resume_control import (CASES, COUNT, CURRENT, EVENT, FILE_THREAD, HEAD, IDLE,
                                        POSTER, SECOND, STOP, SWITCH, TIMER, TWO, Control, Watch,
                                        bundle, run_pair, stock, v, verify_v33)
from test_startup_wake_idle import ENABLE, ENGINE, PINS
from test_startup_workers import CONTROLLER, DEC, INC, PORT, REGS, RETURN

# Idle first, supply setup returns, ready on first poll, extra time at
# each enable (ms), expected finish time (ms). End with the V62 service
# controls so a stubbed controller cannot masquerade as a repeated wake.
PROFILES = ((False, False, True, 0, 41834), (True, False, True, 76, 45948),
            (True, False, False, 278, 46150), (True, True, True, 76, 47240),
            (True, True, False, 278, 50876))


class Continued(Control):
    finishing = resumed = False
    finish_services = Resume.finish_services

    def step(self, cpu, pc, size, data):
        if self.tail_started and pc == DRIVE_REG:
            v.require(self.native and self.in_handler and self.load(CURRENT) == FILE_THREAD,
                      "file setup")
            self.file_tail = list(self.pending)[1:]
            self.file_code = list(self.code)
        if self.finishing:
            if pc == SET:
                self.updates.append(cpu.reg_read(REGS[0]))
            if pc == SWITCH:
                cpu.emu_stop()
                return
        if self.resumed and pc == 0xfe3df88a:
            self.enable_tests.append((self.now, self.load(ENABLE)))
        if self.resumed and pc in (PINS, ENGINE, 0xfe3dde5e):
            self.enable_steps.append((self.now, pc, self.load(ENABLE)))
        if self.resumed and pc == AFTER and self.sampling:
            v.require(self.samples == 512 and self.load(CURRENT) == TWO, "complete second sweep")
            self.endings.append(self.now)
            self.sampling = False
            self.samples = 0
        super().step(cpu, pc, size, data)
        if self.resumed and pc == CONTROLLER and self.load(PORT+32) == 0xb000001:
            v.require(self.load(CURRENT) == TWO and self.load(PORT+12) == 18, "readiness poll")
            self.polls.append(self.now)
            self.value = 17 if self.ready_reply else 0

    def record_enable(self, cpu, access, addr, size, value, data):
        v.require(addr == ENABLE and size == 4, "controller word")
        self.enable_writes.append((self.now, cpu.reg_read(UC_ARM_REG_PC), value))

    def remember(self, task):
        self.task_contexts[task] = (self.cpu.context_save(), self.cpu.reg_read(UC_ARM_REG_LR))

    def finish_file(self):
        # Rejoin V61's two-device services at the constructor return.
        cpu = self.cpu
        self.finishing = True
        self.running_dma = self.loop = False
        self.pending = deque(self.finish_services())
        previous = self.code
        self.code = [*self.file_code, *ROUTE, *TYPES]
        cpu.emu_start(RETURN | 1, STOP, count=50000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == SWITCH and not self.pending
                  and self.updates == [0x80000020, 0x80000021] and self.load(FM+64) == 0x2000
                  and self.load(CURRENT) == IDLE, "file receive")
        self.remember(FILE_THREAD)
        self.finishing = False
        self.running_dma = True
        self.code = previous

    def check_result(self):
        # Queued uses result for the timed-out wrapper address. Restore
        # the original FileMgr return expectation before leaving the worker.
        expected = self.result
        super().check_result()
        self.result = expected
        self.explicit = False
        if not self.stub_setup:
            # Execute V58's pin and controller setup on each actual wake.
            self.code = [*self.code, (PINS, 0xfe3dde32)]
            del self.supplied[PINS], self.supplied[ENGINE]
        self.enable_tests, self.enable_steps, self.enable_writes = [], [], []
        watch = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_enable, begin=ENABLE, end=ENABLE+3)
        self.resumed = True
        self.endings, self.polls, self.updates = [], [], []
        self.watch = self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.record_event, begin=EVENT, end=EVENT+23)
        self.remember(FILE_THREAD)
        start = self.now
        for _ in range(800):
            task = self.load(CURRENT)
            if task == IDLE:
                self.advance_clock()
                continue
            v.require(task in (FILE_THREAD, TWO), "unexpected ready task")
            stop = self.execute_slice(self.start_task(task), RETURN if task == FILE_THREAD else STOP)
            if stop == RETURN:
                break
            v.require(stop == SWITCH, "task wait")
            self.remember(task)
        else:
            raise AssertionError("constructor limit")
        # Only the first wake needs setup if the enable write ran.
        ready_times = [start]
        for i in range(17):
            extra = self.setup_ms if self.stub_setup or not i else 0
            ready_times.append(ready_times[-1]+38+extra)
        post = ready_times[-1]+100
        v.require(self.now == post and self.load(CURRENT) == FILE_THREAD and self.load(COUNT) == 1
                  and self.finishes[20:] == ready_times
                  and len(self.requests_seen) == 38 and self.posts[-1] == (post, FILE_THREAD, 1, 0)
                  and self.load(EVENT+32) == 32, "remaining requests and post")
        self.finish_file()
        for _ in range(1060):
            v.require(self.load(CURRENT) == IDLE and self.load(FQUEUE) == FILE_THREAD
                      and self.load(FQUEUE+16) == 2000, "file queue wait")
            if not self.load(HEAD):
                break
            v.require(self.load(HEAD) == TWO+40, "DMA deadline")
            self.advance_clock()
            v.require(self.load(CURRENT) == TWO and self.execute_slice(self.start_task(TWO)) == SWITCH,
                      "sampling service")
            self.remember(TWO)
        self.cpu.hook_del(watch)
        polls = 1 if self.ready_reply else 5
        starts = self.finishes[20:-1]+[post]
        enables = (starts if self.stub_setup else [start]) if self.timer_first else []
        v.require(self.enable_tests == [(t, int(t not in enables)) for t in starts]
                  and self.enable_steps == [(t, pc, int(pc == 0xfe3dde5e and not self.stub_setup))
                                            for t in enables for pc in (PINS, ENGINE, 0xfe3dde5e)]
                  and self.load(ENABLE) == 1, "controller enable state")
        v.require(self.polls == [t+38+48*i for t in enables for i in range(polls)]
                  and self.delays == 4+(0 if self.ready_reply else 5*len(enables)), "enable timing")
        sweep = post+(self.setup_ms if self.stub_setup else 0)
        # Sampling rewrites the enable word at every 128-comparison boundary,
        # including in the controls that skipped the earlier controller setup.
        writes = [(start, 0xfe3dddcc, 1)] if self.timer_first and not self.stub_setup else []
        for i in range(4):
            t = sweep+i*128*(self.sample_ms+1)
            writes.extend([(t, 0xfe3df150, 0), (t, 0xfe3df17a, 1)])
        v.require(self.enable_writes == writes, "enable writes")
        v.require(self.sweeps == [(1114, 19, 1), (sweep, 38, 1)]
                  and self.endings == [self.now] and self.now == self.finish_ms
                  and self.counts[-2:] == [(post, INC, 0), (self.now, DEC, 1)]
                  and self.timers[-1] == (ARM_TIMER, self.now) and self.load(TIMER) == 49
                  and not self.load(COUNT) and not self.load(HEAD) and self.next_irq is None,
                  "sweep and timer")
        v.require(self.load(EVENT+24) == self.load(EVENT+28) == TWO and not self.load(EVENT+32)
                  and self.load(SECOND+16) == 32 and self.load(SECOND+60) == 32+(32 << 16)
                  and self.cpu.mem_read(POSTER+73, 1) == b"\x02", "remaining waits")
        Watch.check_original(self)


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    packets = stock(data[0])
    runs = 0
    for timer, stub, ready, delay, finish in PROFILES:
        class Probe(Continued):
            timer_first, ready_reply = timer, ready
            stub_setup, setup_ms, finish_ms = stub, delay, finish

        for r in run_pair(Probe, data, packets, "queued", CASES["queued"]):
            runs += 1
        print("PASS: idle", timer, "stub setup", stub, "polls", len(r.polls), "last wrapper", r.finishes[-1],
              "second sweep", r.sweeps[-1][0], "idle timer requested", r.now)
        del r
        collect()
    v.require(runs == 10, "resume coverage")
    print("PASS: 10 explicit resumes, 170 remaining requests, 10 second sweeps, 10 original waits")
    print("LIMIT: explicit resume, supplied readiness, device services and completion times.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
