# SPDX-License-Identifier: GPL-2.0-or-later
"""V45. Replay the captured registration and file sends through DryOS queues."""
from collections import deque
from itertools import product
from pathlib import Path
import sys

from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_R0, UC_ARM_REG_SP)

from test_services import REGS, STACK, STOP
from test_startup_barrier import PM_TASK
from test_startup_defaults import (COMPLETE, Defaults, FLAGS, FM, FM_TASK, Measured, SEQ, STAGE,
                                   bundle, expected_pixels, stock, v, verify_v33)
from test_startup_queue import CURRENT, OWNER, POSTER, PRIORITY, Q, RECV, RW, SWITCH, words
from test_startup_worker import WORKER

CREATE, PM_ENTRY, FM_ENTRY = 0xfe3f4428, 0xfe465ab9, 0xfe5a7dc7
PROP, FILE = 0x330000, 0x330040
PQUEUE, FQUEUE = Q+44, Q+88
TOP = PROP+0x10000
FILE_THREAD = PROP+0x300


class Tasks(Defaults):
    timing = "late"  # collect all six stage sends before replaying their transport
    native = False
    both = False
    buffered = None

    def initial_messages(self):
        super().initial_messages()
        self.capture = []

    def step(self, cpu, pc, size, data):
        if pc == 0xfe0fcf2c and getattr(self, "caller", False):
            cpu.emu_stop()
            return
        if pc in (CREATE, STAGE):
            args = tuple(cpu.reg_read(r) for r in REGS) + (self.load(cpu.reg_read(UC_ARM_REG_SP)),)
            if not self.native:
                if pc == CREATE:
                    if args[4] == PM_ENTRY:
                        self.pm_args = args
                    if args[4] == FM_ENTRY:
                        self.fm_args = args
                elif self.received == [0, 1] and args[0] in (PM_TASK, FM_TASK) and args[2] in (0, 2, 3):
                    self.capture.append(args)
            elif pc == STAGE:
                # Map the fixture task handle to the reconstructed task.
                # The observer FIFO checks the real worker's four arguments.
                if args[0] == FM_TASK:
                    addr, expected, _ = self.pending.popleft()
                    v.require(addr == pc and args == expected, "subscriber post")
                    cpu.reg_write(UC_ARM_REG_R0, FILE)
                else:
                    v.require(args[0] in (PROP, FILE), "unexpected post")
                if cpu.reg_read(UC_ARM_REG_R0) == FILE:
                    self.file_queue.append(args[1:])
                return
        if self.native:
            if pc == 0x2508:
                self.in_handler = True
            if pc == 0x250a and self.in_handler:
                v.require(cpu.reg_read(UC_ARM_REG_R0) == self.result, "worker return")
                self.in_handler = False
            if pc == 0xfe0fd066 and self.both:
                v.require(not cpu.reg_read(UC_ARM_REG_R0) and self.sent == [0, 1, 2]
                          and self.load(self.destination) == 2 and not self.load(Q+12)
                          and self.load(CURRENT) == FILE_THREAD and not self.posts, "stage handoff")
                self.posts.append(2)
                return
            if pc == 0xfe0fce98 and self.both:
                cpu.emu_stop()
                return
            if pc == 0x10ea and cpu.reg_read(UC_ARM_REG_LR) == 0x2621:
                v.require(cpu.reg_read(UC_ARM_REG_R0) == 16, "envelope allocation")
                self.message += 16
                cpu.reg_write(UC_ARM_REG_R0, self.message)
                cpu.reg_write(UC_ARM_REG_PC, 0x2621)
                return
            if pc == 0x1284 and cpu.reg_read(UC_ARM_REG_LR) == 0x24d7:
                self.released.append(cpu.reg_read(UC_ARM_REG_R0))
                cpu.reg_write(UC_ARM_REG_R0, 0)
                cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
                return
            if pc == 0x24e2 and getattr(self, "draining", False):
                if self.loop:
                    cpu.emu_stop()
                    return
                self.loop = True
            if pc == SWITCH:
                self.switches.append(self.load(CURRENT))
            if pc == 0x800054da:
                self.direct.append(self.load(CURRENT))
            if pc in (PM_ENTRY-1, FM_ENTRY-1):
                self.entries.append((pc+1, tuple(cpu.reg_read(r) for r in REGS)))
        super().step(cpu, pc, size, data)

    def check_caller(self):
        # The older fixture supplied this constructor call. Independently
        # run its caller up to the branch into the sequencer constructor.
        cpu = self.cpu
        saved = cpu.context_save()
        cpu.reg_write(UC_ARM_REG_SP, STACK)
        self.caller = True
        with self.allow((0xfe0ef9d6, 0xfe0ef9ec)):
            cpu.emu_start(0xfe0ef9d7, STOP, count=32)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fcf2c and self.load(STACK) == 6
                  and tuple(cpu.reg_read(r) for r in REGS) == (PRIORITY, 0x2800, self.load(0xfe741e48), 0x4594),
                  "sequencer arguments")
        self.caller = False
        cpu.context_restore(saved)

    def setup_tasks(self):
        self.check_caller()
        cpu = self.cpu
        cpu.mem_map(PROP, 0x10000, RW)
        self.entries, self.switches, self.released, self.direct = [], [], [], []
        self.message = PROP+0x4000
        self.contexts = {}
        self.native = True
        self.in_handler = False
        self.native_code = [(CREATE, CREATE+4), (0x2514, 0x2574), (0x24a2, 0x24a6),
                            *WORKER[1:4], (SWITCH, SWITCH+10), (0xfe27d9c4, 0xfe27d9f0)]
        self.code.extend(self.native_code)
        v.require(not self.load(0x5d54) and self.load(CURRENT) == OWNER, "sequencer queue")
        self.store(0x46bc, 3)
        cpu.mem_write(0x5d54, words(PQUEUE, FQUEUE))
        for slot, links in ((PQUEUE, (0, FQUEUE)), (FQUEUE, (PQUEUE, 0))):
            cpu.mem_write(slot, words(*links))
            self.store(slot+40, 0xff)
        for args, task, obj, handle, buf in (
                (self.pm_args, PROP, PQUEUE, 0x40004, PROP+0x1000),
                (self.fm_args, FILE, FQUEUE, 0x60006, PROP+0x2000)):
            title, priority, stack, depth, entry = args
            super().call(CREATE, args, task, (0x10ea, (24,), task), (0x1b90, (depth*4,), buf),
                         (0x203c, (title, priority, stack, 0x24db, task), handle+0x100))
            v.require(self.load(task+16) == handle and self.load(task+20) == entry
                      and self.load(obj+16) == depth and self.load(obj+20) == buf, "task queue")
        v.require(self.pm_args[1:] == (20, 0, 512, PM_ENTRY)
                  and self.fm_args[1:] == (PRIORITY, 0, 2000, FM_ENTRY), "task parameters")

    def block(self, task, thread, queue, priority, top):
        cpu = self.cpu
        saved = cpu.context_save()
        self.store(CURRENT, thread)
        self.store(CURRENT+12, self.set_ready(thread, priority))
        self.store(OWNER+80, TOP-8192-64)
        cpu.mem_write(TOP-8192-8, words(STOP | 1, 0x73))
        cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
        cpu.reg_write(UC_ARM_REG_SP, top)
        cpu.reg_write(UC_ARM_REG_R0, task)
        cpu.reg_write(UC_ARM_REG_LR, STOP | 1)
        cpu.emu_start(0x24db, STOP, count=1500)
        v.require(self.load(CURRENT) == OWNER and self.load(queue) == thread
                  and self.load(queue+12) == 1 and cpu.reg_read(UC_ARM_REG_PC) == STOP, "empty receive")
        cpu.context_restore(saved)

    def start_workers(self):
        if self.both:
            # Supply a lower priority fallback only during the initial empty
            # receive. Restore the sequencer's stock row before the first send.
            temp = self.set_ready(OWNER, PRIORITY+1)
            self.block(FILE, FILE_THREAD, FQUEUE, self.fm_args[1], TOP-0x4000)
            self.cpu.mem_write(temp, bytes(8))
            self.store(CURRENT+12, self.set_ready(OWNER, PRIORITY))
        self.block(PROP, POSTER, PQUEUE, self.pm_args[1], TOP)
        v.require(self.switches == [OWNER]*(1+self.both), "initial switches")

    def consume(self, task, calls):
        cpu = self.cpu
        saved = cpu.context_save()
        self.pending = deque(calls)
        self.draining, self.loop = True, False
        if self.both and task not in self.contexts:
            cpu.context_restore(self.stage_context)
            self.destination = cpu.reg_read(REGS[1])
            self.loop = True  # first FileMgr receive is already waiting
            start = RECV
        elif task in self.contexts:
            cpu.context_restore(self.contexts[task])
            start = 0x24e3
        else:
            cpu.reg_write(UC_ARM_REG_CPSR, 0x73)
            cpu.reg_write(UC_ARM_REG_SP, TOP if task == PROP else TOP-0x4000)
            cpu.reg_write(UC_ARM_REG_R0, task)
            start = 0x24db
        cpu.emu_start(start, STOP, count=50000)
        self.draining = False
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0x24e2 and not self.pending, "worker dispatch")
        if self.both:
            v.require(self.load(CURRENT) == FILE_THREAD and self.load(Q) == OWNER
                      and self.load(Q+12) == 1, "sequencer did not yield to file task")
        self.contexts[task] = cpu.context_save()
        cpu.context_restore(saved)

    def call(self, name, args, expected, *calls, **options):
        if not self.native or name not in (PM_ENTRY, FM_ENTRY):
            return super().call(name, args, expected, *calls, **options)
        self.result = expected
        count = len(self.entries)
        if name == PM_ENTRY and self.buffered is None:
            v.require(args == self.capture[count][1:], "manager order")
            super().call(STAGE, (PROP, *args), 0, *calls, limit=60000)
            v.require(self.load(CURRENT) == OWNER and self.load(PQUEUE) == POSTER
                      and self.switches == [OWNER]*(1+self.both)+[POSTER, OWNER]*(count+1), "post and reblock")
        else:
            self.consume(PROP if name == PM_ENTRY else FILE, calls)
        v.require(self.entries[count:] == [(name, args)], "worker arguments")

    def transport(self):
        pm = [(PM_TASK, self.manager_addr, 3, packet, 16+count*4)
              for packet, count in zip(self.packets, (11, 37, 4, 6))]
        fm = [(FM_TASK, FM, 0, 0, 0), (FM_TASK, FM, 2, COMPLETE, 0x2000)]
        v.require(self.capture == pm+fm and list(self.file_queue) == [a[1:] for a in fm], "stage sends")
        # Actor creation and registration allocation have already run.
        # Replay the six captured sends in order, with no modeled post
        # results. Only the three buffered controls delay manager dispatch.
        self.file_queue.clear()
        self.setup_tasks()
        if self.buffered is None:
            self.start_workers()
        else:
            for msg in pm:
                super().call(STAGE, (PROP, *msg[1:]), 0)
            v.require(self.load(PQUEUE+16) == 512+(4 << 16), "property backlog")
        cut = self.buffered or 0
        for msg in fm[:cut]:
            super().call(STAGE, (FILE, *msg[1:]), 0)
        self.register_subscriber()
        v.require(self.entries == [(PM_ENTRY, a[1:]) for a in pm], "property worker order")
        self.timing = ("early", "between", "late")[cut]
        for msg in fm[cut:]:
            super().call(STAGE, (FILE, *msg[1:]), 0)
        v.require(self.load(FQUEUE+16) == 2000+((24-self.both) << 16), "file backlog")
        self.check_file()
        direct = [OWNER]*4 if self.buffered is None else []
        if self.both:
            direct.insert(2, POSTER)
        v.require(self.load(FQUEUE+16) == 2000 and self.load(PQUEUE+16) == 512
                  and len(self.entries) == len(self.released) == 28 and not self.in_handler
                  and set(self.released) == set(range(PROP+0x4010, PROP+0x41d0, 16))
                  and self.direct == direct, "transport history")
        if not self.both:
            self.done()

    def done(self):
        for block in self.native_code:
            self.code.remove(block)
        self.native = False

    def queue_steps(self, service, args, result):
        steps = super().queue_steps(service, args, result)
        if service == RECV and self.both and self.received == [0, 1] and self.handoff:
            self.stage_resume = 0xfe0fce99
        return steps

    def resume(self):
        cpu = self.cpu
        cpu.context_restore(self.contexts[FILE])
        cpu.emu_start(0x24e3, STOP, count=2000)
        v.require(cpu.reg_read(UC_ARM_REG_PC) == 0xfe0fce98 and self.load(CURRENT) == OWNER
                  and self.switches[-2:] == [FILE_THREAD, OWNER] and self.load(FQUEUE) == FILE_THREAD
                  and self.direct[-1] == FILE_THREAD, "resume after file task blocked")
        self.stage_context = cpu.context_save()
        self.stage_stack = bytes(cpu.mem_read(self.stage_top-4096, 4096))
        self.handoff = True
        self.done()

    def signal(self, mask):
        if mask == 0x80:
            self.transport()
            return
        super().signal(mask)
        if self.both and mask == 0x100000:
            self.resume()

def main(out, rom):
    data = bundle(out, rom, verify_v33)
    pixels, packets = expected_pixels(*data[1:3]), stock(data[0])
    complete = held = 0
    for label, waiting, cut in (("both waiting", True, None), ("manager waiting", False, None),
                                ("buffered before", False, 0), ("buffered between", False, 1),
                                ("buffered after", False, 2)):
        class Probe(Tasks):
            both, buffered = waiting, cut

        for pool, thumb, ten, kind in product(FLAGS, FLAGS, FLAGS, (0, 14)):
            r = Probe.__new__(Probe)
            try:
                r.__init__(data, packets, thumb, pool, ten, kind, "last")
            except Measured:
                v.require(cut == 2 and r.load(SEQ+32) == 0x80, "unexpected stage-one wait")
                held += 1
            else:
                v.require(cut != 2, "late stage advanced")
                r.finish_start(pixels)
                complete += 1
        print("PASS:", label, "16 starts, 4 registrations and 24 file deliveries each")
    v.require((complete, held) == (64, 16), "scheduler coverage")
    print("PASS: 80 starts, 64 verified menus, 16 pending 0x80 in the forced late control")
    print("LIMIT: captured sends replayed with supplied ready lists, allocation and device services.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
