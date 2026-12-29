# SPDX-License-Identifier: GPL-2.0-or-later
"""V46. Start both DryOS workers and carry stage-zero traffic into registration."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from test_services import REGS, STOP
from test_startup_defaults import Measured, PM
from test_startup_tasks import (COMPLETE, CREATE, CURRENT, Defaults, FILE, FILE_THREAD, FLAGS, FM,
                                FM_ENTRY, FM_TASK, FQUEUE, OWNER, PM_ENTRY, PM_TASK, PQUEUE,
                                PRIORITY, PROP, RW, SEQ, STAGE, SWITCH, TOP, Tasks,
                                WORKER, bundle, expected_pixels, stock, v, verify_v33, words)

MANAGER = FILE_THREAD-84
START = [(0x203c, 0x20b0), (0x1c90, 0x1ca0), (0x80000b88, 0x80000c28),
         (0x800009ec, 0x80000a46), (0x80000a96, 0x80000aae), (0x80000d14, 0x80000d58),
         (0x80001632, 0x80001670), (0x80001722, 0x8000186c), (0x80001a3e, 0x80001a52),
         (0x80001e04, 0x80001e12), (0x80002660, 0x80002688), (0x800026c4, 0x80002700),
         (0x80006dd8, 0x80006ddc), (0xfe0f782c, 0xfe0f783e), (0x80006f7c, 0x80006f80),
         (0xfe27da3a, 0xfe27da4c), (CREATE, CREATE+4), (0x2514, 0x2574), (0x24a2, 0x24a6),
         *WORKER[1:4], (SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)]


class Traffic(Tasks):
    scenario = "normal"
    queued_defaults = 22
    posts_during_drain = 0
    both = False
    early = False
    pausing = False
    cut = None

    def initial_messages(self):
        cpu = self.cpu
        self.check_caller()
        # Two free DryOS task records, two free queue slots and supplied
        # stack storage. DryOS builds both entry frames and ready lists.
        cpu.mem_map(PROP, 0x10000, RW)
        self.entries, self.switches, self.released, self.direct = [], [], [], []
        self.started, self.activated = [], []
        self.draining = self.started_file = False
        self.message = PROP+0x4000
        self.contexts = {}
        self.in_handler = False
        self.store(0x46bc, 3)
        cpu.mem_write(0x5d54, words(PQUEUE, FQUEUE))
        for slot, links in ((PQUEUE, (0, FQUEUE)), (FQUEUE, (PQUEUE, 0))):
            cpu.mem_write(slot, words(*links))
            self.store(slot+40, 0xff)
        self.store(0x46ac, 32)
        self.store(0x46b0, 2)
        self.store(0x5c74, 0x2000)
        cpu.mem_write(0x467c, words(MANAGER, MANAGER, FILE_THREAD))
        self.store(MANAGER+4, FILE_THREAD)
        self.store(FILE_THREAD, MANAGER)
        for index, thread in enumerate((MANAGER, FILE_THREAD), 1):
            self.store(thread+64, index)
            cpu.mem_write(thread+73, b"\xff")
        self.delay_start = self.scenario == "queued"
        if self.delay_start:
            # Control only. A higher priority sender holds the CPU until
            # one message has buffered. Restore 25 and rescan from row 19.
            cpu.mem_write(self.row, bytes(8))
            self.sending = self.set_ready(OWNER, 19)
            self.store(CURRENT+12, self.sending)
        self.launch(self.pm_args, PROP, PROP+0x1000, TOP-0x2000)
        v.require(self.load(PQUEUE) == (0 if self.delay_start else MANAGER)
                  and self.started == ([] if self.delay_start else [(MANAGER, PROP)]), "manager availability")
        self.early = True
        super().initial_messages()

    def launch(self, args, task, buf, stack):
        self.native = True
        thread = MANAGER if task == PROP else FILE_THREAD
        with self.allow(*START):
            Defaults.call(self, CREATE, args, task, (0x10ea, (24,), task), (0x1b90, (args[3]*4,), buf),
                          (0x80001e62, (0, 8192), stack), limit=20000)
        self.native = False
        v.require(self.load(thread+8) == args[1] and self.load(thread+12) == 0x24db
                  and self.load(thread+16) == task and self.load(thread+28) == stack
                  and self.load(thread+32) == 8192 and self.load(task+12) == self.load(thread+64)*2
                  and self.load(task+20) == args[4], "task creation")

    def step(self, cpu, pc, size, data):
        if self.pausing and pc == 0x24e2 and len(self.entries) > self.before:
            cpu.emu_stop()
            return
        if pc == STAGE and not self.native and self.early and self.received == [0, 1]:
            v.require(not self.load(CURRENT+4) and not (self.load(OWNER+72) >> 24),
                      "dispatch deferred in captured sends")
        if self.native and pc == 0x24da:
            self.started.append((self.load(CURRENT), cpu.reg_read(UC_ARM_REG_R0)))
        if self.native and pc == 0x800009ec:
            self.activated.append((cpu.reg_read(REGS[0]), cpu.reg_read(REGS[1])))
        if self.native and pc == 0x24e2 and self.draining and not self.contexts:
            # This FileMgr was ready, not already blocked on a receive.
            if not self.started_file:
                self.loop = False
                self.started_file = True
        super().step(cpu, pc, size, data)

    def buffer_registrations(self, count, calls):
        cpu = self.cpu
        if count == 5:
            # Control only. Supply a nonzero dispatch nesting byte for
            # three registrations and zero, one or two file sends. The
            # first handoff wakes the receiver, the other two buffer.
            v.require(not cpu.mem_read(OWNER+75, 1)[0], "sender lock")
            cpu.mem_write(OWNER+75, b"\x01")
            for i, msg in enumerate(self.capture[1:4]):
                Defaults.call(self, STAGE, (PROP, *msg[1:]), 0)
                v.require(self.load(PQUEUE+16) == 512+(i << 16) and self.load(CURRENT) == OWNER,
                          "registration backlog")
            for msg in self.capture[4:4+self.cut]:
                Defaults.call(self, STAGE, (FILE, *msg[1:]), 0)
            cpu.mem_write(OWNER+75, b"\0")
            cpu.reg_write(UC_ARM_REG_SP, TOP-0x7800)
            cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
            start = 0x80000a97
        else:
            cpu.context_restore(self.delayed)
            start = 0x24e3
        self.pending = deque(calls)
        self.before = count
        self.pausing = count < 7
        cpu.emu_start(start, STOP, count=60000)
        v.require(not self.pending and cpu.reg_read(UC_ARM_REG_PC) == (0x24e2 if self.pausing else STOP)
                  and self.load(PQUEUE+16) == 512+((7-count) << 16), "registration drain")
        self.delayed = cpu.context_save()
        self.pausing = False

    def call(self, name, args, expected, *calls, **opts):
        if name != PM_ENTRY or not self.early:
            return super().call(name, args, expected, *calls, **opts)
        count = len(self.entries)
        if count == 5:
            # The file constructor falls between registrations one and two.
            # Keep the task allocation separate from the packet heap.
            original = self.code
            self.code = [r for r in original if not r[0] <= 0x10ea < r[1]]
            try:
                self.launch(self.fm_args, FILE, PROP+0x2000, TOP-0x6000)
            finally:
                self.code = original
            v.require(self.started == [(MANAGER, PROP)] and self.load(CURRENT) == OWNER
                      and not self.load(FQUEUE) and self.load(FQUEUE+16) == 2000
                      and self.load(self.row+4) == FILE_THREAD, "file readiness")
        self.native = True
        self.result = expected
        with self.allow(*START):
            if self.cut is not None and count >= 5:
                self.buffer_registrations(count, calls)
                v.require(self.entries[count:] == [(name, args)], "queued delivery")
                self.native = False
                return
            if count == 0 and self.delay_start:
                Defaults.call(self, STAGE, (PROP, *args), 0)
                v.require(self.load(PQUEUE+16) == 512+(1 << 16) and not self.entries, "initial backlog")
                self.cpu.mem_write(self.sending, bytes(8))
                self.set_ready(OWNER, PRIORITY)
                Defaults.call(self, 0x80000a97, (), None, *calls, limit=60000)
            else:
                Defaults.call(self, STAGE, (PROP, *args), 0, *calls, limit=60000)
        self.native = False
        v.require(self.entries[count:] == [(name, args)] and self.load(CURRENT) == OWNER
                  and self.load(PQUEUE) == MANAGER and self.load(PQUEUE+16) == 512
                  and self.switches == [MANAGER, OWNER]*(count+2-self.delay_start), "manager did not return to wait")

    def done(self):
        del self.code[self.base_code:self.base_code+len(START)]
        self.native = False

    def transport(self):
        # Replay the captured calls in their original order. The V34
        # fixture schedules the initial owner and notification messages.
        v.require(self.pm_args[1:] == (20, 0, 512, PM_ENTRY)
                  and self.fm_args[1:] == (PRIORITY, 0, 2000, FM_ENTRY), "worker parameters")
        pm = self.manager_addr
        early = [(pm, 14, 0, 1), (pm, 0, PM+0x800, 32),
                 (pm, 10, self.buffer, 20), (pm, 10, self.buffer+20, 20)]
        packets = [(pm, 3, packet, 16+count*4)
                   for packet, count in zip(self.packets, (11, 37, 4, 6))]
        pair = [(FM, 0, 0, 0), (FM, 2, COMPLETE, 0x2000)]
        v.require(self.capture == [(PM_TASK, *a) for a in packets]+[(FM_TASK, *a) for a in pair]
                  and list(self.file_queue) == pair and self.entries == [(PM_ENTRY, a) for a in early]
                  and self.load(pm+24) == 0, "initial traffic")
        self.file_queue.clear()
        self.cut = {"before": 0, "between": 1, "after": 2}.get(self.scenario)
        self.register_subscriber()
        v.require(self.entries == [(PM_ENTRY, a) for a in early+packets]
                  and self.load(FQUEUE+16) == 2000+((self.queued_defaults+(self.cut or 0)) << 16), "registrations")
        self.early = False
        self.native_code = list(START)
        self.base_code = len(self.code)
        self.code.extend(self.native_code)
        self.native = self.both = True
        self.timing = ("early", "between", "late")[self.cut or 0]
        for msg in pair[self.cut or 0:]:
            Defaults.call(self, STAGE, (FILE, *msg), 0)
        total = self.queued_defaults + len(pair)
        v.require(self.load(FQUEUE+16) == 2000+(total << 16), "file queue")
        self.check_file()
        total += self.posts_during_drain
        direct = 8-int(self.delay_start)-(2 if self.cut is not None else 0)
        v.require(self.activated == [(MANAGER, 1), (FILE_THREAD, 1)]
                  and self.started == [(MANAGER, PROP), (FILE_THREAD, FILE)]
                  and self.direct == [OWNER]*direct
                  and self.switches == [MANAGER, OWNER]*(direct+1)+[FILE_THREAD]
                  and len(self.entries) == len(self.released) == total+8
                  and set(self.released) == set(range(PROP+0x4010, PROP+0x4010+16*(total+8), 16))
                  and self.load(PQUEUE+16) == 512 and self.load(FQUEUE+16) == 2000
                  and not self.load(OWNER+72) >> 24, "task history")


def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for name in ("normal", "queued", "before", "between", "after"):
        class Probe(Traffic):
            scenario = name

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(name == "after" and r.load(SEQ+32) == 0x80, "unexpected wait")
                held += 1
            else:
                v.require(name != "after", "unexpected completion")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", name, "16 starts, 8 property and 24 file worker messages per start")
    v.require((complete, held) == (64, 16), "traffic coverage")
    print("PASS: 80 starts, 64 verified menus and 16 pending 0x80")
    print("LIMIT: reconstructed task pool, captured sends, supplied prior traffic and scheduling controls.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
