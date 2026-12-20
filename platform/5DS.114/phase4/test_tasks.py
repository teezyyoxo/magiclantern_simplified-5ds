"""Cooperative replay of the ordinary 5DS task batch. No live scheduler or MMIO."""
from collections import deque
from dataclasses import dataclass

from unicorn import UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_callbacks import Callbacks, SEMAPHORES
from test_services import REGS, STACK, STOP
from test_worker import (CREATE, GIVE, NAME, STUBS, SYMBOLS, TABLE, TAKE, TASK,
                         VENEERS, context, inputs, v)

RX = VENEERS["msg_queue_receive"][0]
TX = VENEERS["msg_queue_post"][0]
LOCK = VENEERS["AcquireRecursiveLock"][0]
UNLOCK = VENEERS["ReleaseRecursiveLock"][0]
SLEEP = STUBS["msleep"]
MENU, SHOOT = "menu_redraw_task", "shoot_task"
QUEUES = {MENU: 0x144, SHOOT: 0x146}
SIGNALS = {"menu_task": "gui", "focus_task": "focus_task_sem", "notifybox_task": "nbox_show_sem"}
# Expected first blocking point and steady idle interval, in milliseconds.
WAITS = {
    "console_task": (200, 200), "menu_task": (500, 500), MENU: (500, 500),
    "debug_task": (200, 200), "redraw_task": (50, 50), "tweak_task": (50, 50),
    "focus_misc_task": (100, 100), "focus_task": (500, 500), "notifybox_task": (500, 500),
    SHOOT: (200, 200), "clock_task": (200, 200), "audio_common_task": (11, 11),
    "livev_loprio_task": (500, 200), "livev_hiprio_task": (1000, 100), "cls_task": (100, 100),
}


@dataclass
class Task:
    name: str
    entry: int
    record: int
    descriptor: int
    stack: int
    size: int
    saved: object = None
    wait: tuple = ()
    entered: int = 0
    exited: bool = False


class Batch(Callbacks):
    active = None
    lock_fault = None
    fail_notification = False

    def boot(self, data):
        s = data[2]
        self.prepare(s, None)
        self.cpu.mem_map(0x5000, 0x2000, UC_PROT_READ)  # half shutter and GUI mode
        self.cpu.mem_map(0xc0242000, 0x1000, UC_PROT_READ)  # private 20-bit timer
        self.batch, self.pending_words, self.posts, self.signals = {}, {}, [], {}
        self.capture_lock = False
        self.acquisitions = 0
        self.produce()
        self.signal()
        self.launch_worker()
        v.require(set(self.batch) == WAITS.keys() and self.tasks == 15, "registered tasks")
        v.require(not self.posts and not self.held, "early post or held initialization lock")
        self.call(s["ml_tasks_running"], (), 1)
        self.idle = self.cpu.context_save()
        self.screen(False)

    def launch_worker(self):
        self.call(self.s["my_big_init_task"], (0,), None, limit=500000)

    def screen(self, on):
        self.cpu.mem_write(0x4bb5, bytes([not on]))

    def produce(self):
        for key in ("menu_redraw", "shoot_task_redraw", "_lv_vsync_signal"):
            self.call(self.s[key], (), None)

    def signal(self):
        self.call(self.s["gui_open_menu"], (), None)
        self.call(self.s["lens_focus_start"], (1,), None)
        self.call(self.s["NotifyBox"], (100, NAME), None, limit=5000)

    def respond(self, pc, a, b, c, d):
        if pc == TAKE and self.fail_notification:
            v.require(SEMAPHORES[(a - 0x82) // 2] == "nbox_done_sem", "notification mutex")
            self.fail_notification = False
            return 7
        if pc == GIVE and a in self.signals and SEMAPHORES[(a - 0x82) // 2] in SIGNALS.values():
            v.require(not self.signals[a], "duplicate signal")
            self.signals[a] = 1
            return 0
        if pc == TX:
            v.require(a in QUEUES.values() and b == 1, "redraw word or destination")
            full = a in self.pending_words
            self.posts.append((a, full))
            self.pending_words.setdefault(a, b)
            return 13 if full else 0
        if pc == STUBS["task_create"]:
            index = self.tasks
            record = self.load(self.cpu.reg_read(UC_ARM_REG_SP))
            name = self.string(a)
            expected = self.s["_tasks_start"] + index * 20
            v.require(record == expected and (a, b, c) ==
                      (self.load(record), self.load(record + 8), self.load(record + 12)),
                      "task name, priority, stack and record")
            # Leave unmapped pages between stacks. The descriptor belongs to
            # the same synthetic DryOS table used by the initialization test.
            stack = 0x1000000 + index * 0x10000
            self.cpu.mem_map(stack, c, UC_PROT_READ | UC_PROT_WRITE)
            slot = index + 42
            desc = TABLE + slot * 0x54
            for offset, value in ((0x24, a), (0x30, desc), (0x40, 0x120001 + slot)):
                self.store(desc + offset, value)
            self.batch[name] = Task(name, self.load(record + 4), record, desc, stack, c)
        if self.active and pc in (LOCK, UNLOCK):
            v.require(self.active.name == SHOOT and a == 0x122, "capture lock owner")
            v.require(self.capture_lock == (pc == UNLOCK), "unbalanced capture lock")
            if pc == LOCK and self.lock_fault:
                if self.lock_fault == "failed":
                    return 7
                self.store(self.s["ml_shutdown_requested"], 1)
            self.capture_lock = pc == LOCK
            self.acquisitions += int(pc == LOCK)
            return 0
        if self.active:
            v.require(pc not in (CREATE, VENEERS["msg_queue_create"][0],
                                 VENEERS["CreateRecursiveLock"][0]), "late resource creation")
        result = super().respond(pc, a, b, c, d)
        if pc == CREATE:
            self.signals[result] = b
        return result

    def step(self, cpu, pc, size, unused):
        task = self.active
        if not task:
            return super().step(cpu, pc, size, unused)
        if pc == task.entry:
            task.entered += 1
            v.require(cpu.reg_read(REGS[0]) == self.load(task.record + 16), "task argument")
        if any(lo <= pc < hi for lo, hi in self.code):
            return
        sp = cpu.reg_read(UC_ARM_REG_SP)
        v.require(task.stack <= sp <= task.stack + task.size and sp % 8 == 0, "task stack")
        a, b, c, d = (cpu.reg_read(reg) for reg in REGS)
        if pc in (SLEEP, RX) or (pc == TAKE and b):
            v.require(not self.held and not self.capture_lock, "blocked with lock held")
            if pc == RX:
                v.require(QUEUES.get(task.name) == a and task.stack <= sp <= b
                          and b + 4 <= task.stack + task.size and b % 4 == 0, "queue owner/output")
            if pc == TAKE:
                v.require(a in self.signals and SEMAPHORES[(a - 0x82) // 2] == SIGNALS[task.name],
                          "signal owner")
            task.wait = (pc, a, b, c)
            cpu.emu_stop()
            return
        answer = self.respond(pc, a, b, c, d)
        cpu.reg_write(REGS[0], answer)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def execute(self, start, limit):
        self.cpu.emu_start(start, STOP, count=limit)

    def advance(self, name, error=None, limit=100000):
        task = self.batch[name]
        v.require(not task.exited, "resumed finished task")
        self.active = task
        self.store(SYMBOLS["current_task"], task.descriptor)
        if task.saved is None:
            self.cpu.context_restore(self.idle)
            self.cpu.reg_write(UC_ARM_REG_SP, task.stack + task.size)
            self.cpu.reg_write(UC_ARM_REG_LR, STOP)
            self.cpu.reg_write(REGS[0], task.record)
            start = self.s["start_registered_task"]
        else:
            self.cpu.context_restore(task.saved)
            pc, a, b, c = task.wait
            result = 0
            if error is not None:
                v.require(pc in (RX, TAKE), "fault target")
                result = error
            elif pc == RX:
                if a in self.pending_words:
                    self.store(b, self.pending_words.pop(a))
                else:
                    result = 9
            elif pc == TAKE:
                if self.signals[a]:
                    self.signals[a] -= 1
                else:
                    result = 9
            self.cpu.reg_write(REGS[0], result)
            start = self.cpu.reg_read(UC_ARM_REG_LR)
        task.wait = ()
        self.execute(start, limit)
        task.saved = self.cpu.context_save()
        task.exited = self.cpu.reg_read(UC_ARM_REG_PC) == STOP
        v.require(task.entered == 1 and (task.wait or task.exited), f"stalled {name}")
        if task.exited:
            v.require(self.cpu.reg_read(UC_ARM_REG_SP) == task.stack + task.size,
                      f"unbalanced stack {name}")
        self.active = None
        self.store(SYMBOLS["current_task"], TASK)
        self.cpu.context_restore(self.idle)

    def check_wait(self, name, delay):
        pc, a, b, c = self.batch[name].wait
        expected = RX if name in QUEUES else TAKE if name in SIGNALS else SLEEP
        v.require(pc == expected and {RX: c, TAKE: b, SLEEP: a}[pc] == delay,
                  f"{name} wait {pc:#x} {a} {b} {c}")


def check_gui(data, stopped=False):
    # The separate Canon GUI override runs continuously, even if ML stops.
    # Exercise an invalid handle, repair, stale output, and empty counter.
    s = data[2]
    q = SYMBOLS["gui_main_struct"] + 0x30
    count = SYMBOLS["gui_main_struct"] + 0x0c
    event = 0x106000
    r = context(*data)
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.store(count, 2)
    kind = 0 if stopped else 1
    r.store(event, kind)
    if stopped:
        r.store(event + 4, 0x0d)  # erase would normally request the ML menu
        r.store(s["ml_started"], 1)
        r.store(s["ml_shutdown_requested"], 1)
    handler = r.load(0xfe743808 + 4 * kind) & ~1

    def retry(handle, remaining):
        def wake(delay):
            v.require(not r.load(s["ml_gui_running"]) and r.load(count) == remaining,
                      "GUI error changed count or retained readiness")
            r.store(q, handle)
            return 0
        return (SLEEP, (20,), wake)

    def receive(word, expected):
        def deliver(queue, output, timeout):
            v.require(r.load(s["ml_gui_running"]) == 1 and r.load(count) == expected,
                      "GUI count or readiness")
            if word is None:
                return 7  # failure leaves the last output untouched
            r.store(output, word)
            return 0
        return (RX, (0x102, None, 0), deliver)

    def stop(queue, output, timeout):
        r.cpu.emu_stop()
        return 0

    r.pending = deque([(SYMBOLS["gui_init_end"] & ~1, (), 0),
                       retry(5, 2), retry(0x102, 2), receive(event, 2), (handler, (event,), 0),
                       receive(None, 1), retry(0x102, 1), receive(0, 1), receive(0, 0),
                       (RX, (0x102, None, 0), stop)])
    r.cpu.emu_start(s["ml_gui_main_task"], STOP, count=5000)
    v.require(not r.pending and not r.load(count), "GUI dispatch or counter underflow")
    print("PASS: GUI queue recovery, one event dispatch, failed receive and counter floor")


def run(data):
    check_gui(data)
    s = data[2]
    r = context(*data, replay_type=Batch)
    r.boot(data)
    for i in range(4):
        r.store(0xc0242014, (900000 + 200000 * i) % 0x100000)
        for name in (reversed(WAITS) if i % 2 else WAITS):
            r.advance(name)
            r.check_wait(name, WAITS[name][int(i > 0)])
    r.call(s["get_seconds_clock"], (), 1)
    r.call(s["get_audio_levels"], (), None)
    v.require(not any(r.cpu.mem_read(r.cpu.reg_read(REGS[0]), 32)), "unverified audio levels")
    v.require(not r.pending_words and not r.held and r.acquisitions == 4, "idle ownership")

    # Both consumers wait while the real ML producer routines post twice.
    r.screen(True)
    r.produce()
    r.produce()
    v.require(r.posts == [(q, full) for full in (False, True) for q in QUEUES.values()],
              "one pending repaint per queue")
    r.advance(MENU)
    r.check_wait(MENU, 500)
    v.require(r.pending_words == {QUEUES[SHOOT]: 1}, "menu drained shooting queue")
    r.advance(SHOOT)
    r.check_wait(SHOOT, 50)
    v.require(not r.pending_words, "shooting queue not consumed")
    r.screen(False)
    for name in (*QUEUES, *SIGNALS):
        r.advance(name, error=7)
        v.require(r.batch[name].wait[:2] == (SLEEP, 50), f"{name} error backoff")
        r.advance(name)
        r.check_wait(name, WAITS[name][1])

    # Cancel a focus command before the worker wakes. An unsuccessful
    # notification mutex take must not signal a consumer or release a lock.
    r.call(s["lens_focus_start"], (1,), None)
    r.call(s["lens_focus_stop"], (), None)
    r.advance("focus_task")
    r.check_wait("focus_task", 500)
    r.fail_notification = True
    r.call(s["NotifyBox"], (100, NAME), None)
    v.require(not r.fail_notification and not r.held and
              not r.signals[r.batch["notifybox_task"].wait[1]], "notification mutex failure")

    # Wake all three signal consumers and both queues, then shut down
    # before any consumer resumes. No lens, menu or drawing work may start.
    r.signal()
    handles = [r.batch[name].wait[1] for name in SIGNALS]
    v.require(all(r.signals[h] == 1 for h in handles), "signal delivery")
    r.screen(True)
    r.produce()
    r.store(s["ml_shutdown_requested"], 1)
    r.call(s["ml_tasks_running"], (), 0)
    r.produce()
    r.signal()
    v.require(len(r.posts) == 6, "post during shutdown")
    acquired = r.acquisitions
    for name in WAITS:
        r.advance(name)
        v.require(r.batch[name].exited, f"shutdown stalled {name}")
    v.require(not r.pending_words and not r.held and not r.capture_lock and
              acquired == r.acquisitions, "shutdown lock or queue")
    v.require(all(not r.signals[h] for h in handles),
              "signal not consumed")
    for fault in ("failed", "shutdown"):
        probe = context(*data, replay_type=Batch)
        probe.boot(data)
        probe.advance(SHOOT)
        probe.lock_fault = fault
        probe.advance(SHOOT)
        v.require(probe.batch[SHOOT].exited and not probe.capture_lock and
                  probe.acquisitions == (1 if fault == "failed" else 2), "reacquire fault")
    print("PASS: 15 linked task bodies, separate stacks, idle waits, timer wrap and shutdown")
    print("PASS: two one-slot queues, duplicate posts, signal and receive errors, capture lock")


if __name__ == "__main__":
    run(inputs())
