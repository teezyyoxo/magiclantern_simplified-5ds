"""Replay the real ML callback sequence with isolated memory and OS services."""
import gc
import struct

from unicorn import UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

from test_services import REGS, Replay, STACK
from test_worker import (CREATE, DEBUG, DIR, FAIL, GIVE, SERVICES, STUBS, SYMBOLS,
                         TAKE, VENEERS, context, inputs, intercept, private_heap, records, v)

POOL, FRAME = 0x500000, 518400
SEMAPHORES = ("mem_sem", "ml_cbr_lock_sem", "menus", "gui", "menu_r", "beep_sem",
              "", "", "focus_sem", "focus_task_sem", "nbox_show_sem", "nbox_done_sem",
              "set_maindial_sem", "lvinfo_sem", "raw_sem")


class Callbacks(Replay):
    def prepare(self, s, fault, real_allocator=False):
        self.s, self.fault = s, fault
        self.top = POOL
        self.cpu.mem_map(POOL, 0x200000, UC_PROT_READ | UC_PROT_WRITE)
        if not self.load(s["rgb_vram_info"]):
            self.store(s["rgb_vram_info"], 0x108000)
            self.store(SYMBOLS["_rgb_vram_info"], 0x108000)
            self.store(0x108000, 0x900000)
        # File fonts have a dedicated replay. Here they succeed. Real menu,
        # property, configuration, debug and all INIT_FUNC bodies execute.
        boundaries = ["memset", "_load_fonts", "ml_assert_handler"]
        if not real_allocator:
            boundaries += ["__mem_malloc", "__mem_free"]
        intercept(self, [s[k] for k in boundaries])
        self.init = [entry for _, entry, *_ in records(self, s, "init_funcs")]
        self.called, self.allocations, self.freed, self.sems = [], [], [], []
        self.tasks = self.registrations = self.power = self.locks = self.queues = 0
        self.paths, self.held = [], set()

    def string(self, addr):
        return bytes(self.cpu.mem_read(addr, 128)).split(b"\0", 1)[0].decode() if addr else ""

    def step(self, cpu, pc, size, _):
        if pc in self.init:
            self.called.append(pc)
        if any(lo <= pc < hi for lo, hi in self.code):
            return
        sp = cpu.reg_read(UC_ARM_REG_SP)
        v.require(STACK - 0x4000 <= sp <= STACK and sp % 8 == 0, "service stack")
        args = [cpu.reg_read(x) for x in REGS]
        ans = self.respond(pc, *args)
        cpu.reg_write(REGS[0], ans)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def respond(self, pc, a, b, c, d):
        s = self.s
        if pc == CREATE:
            self.sems.append(self.string(a))
            index = len(self.sems)
            return 5 if self.fault == ("sem", index) else 0x80 + index * 2
        if pc == TAKE:
            v.require(a and not (a & 1) and a not in self.held, "invalid semaphore take")
            if self.fault in ("take", "menu") and a == (0x84 if self.fault == "take" else 0x86):
                return 9
            self.held.add(a)
        elif pc == GIVE:
            self.held.remove(a)
        elif pc == s["_load_fonts"]:
            return 1
        elif pc == s["__mem_malloc"]:
            v.require(b == 0 and 0 < a <= FRAME, "callback allocation")
            self.allocations.append((self.top, a))
            if self.fault == ("alloc", len(self.allocations)):
                return 0
            self.top += (a + 63) & ~63
            return self.allocations[-1][0]
        elif pc == s["__mem_free"]:
            v.require(a in dict(self.allocations) and a not in self.freed, "callback free")
            self.freed.append(a)
        elif pc == s["memset"]:
            v.require(c <= FRAME, "fill length")
            self.cpu.mem_write(a, bytes([b & 255]) * c)
            return a
        elif pc == VENEERS["CreateRecursiveLock"][0]:
            self.locks += 1
            return 5 if self.fault == ("lock", self.locks) else 0x11e + 2 * self.locks
        elif pc in (VENEERS["AcquireRecursiveLock"][0], VENEERS["ReleaseRecursiveLock"][0]):
            v.require(a == 0x120, "display lock")
        elif pc == STUBS["bzero32"]:
            v.require(a == self.allocations[-1][0] and b == FRAME, "mirror clear")
            self.cpu.mem_write(a, bytes(b))
        elif pc == VENEERS["msg_queue_create"][0]:
            self.queues += 1
            name = ("menu_redraw_mq", "shoot_task_mqueue")[self.queues - 1]
            v.require(self.string(a) == name and b == 1, "startup queue")
            return 0 if self.fault == ("queue", self.queues) else 0x142 + 2 * self.queues
        elif pc == SERVICES["prop_register_slave"][0]:
            self.registrations += 1
            v.require(b == 101 and c and not d, "property registration")
            ids = struct.unpack("<101I", self.cpu.mem_read(a, 404))
            v.require(len(set(ids)) == b, "duplicate property IDs")
        elif pc == SERVICES["_FIO_FindFirstEx"][0]:
            self.paths.append(self.string(a))
            return DIR if self.paths[-1] == "B:/ML" else FAIL
        elif pc == SERVICES["FIO_FindClose"][0]:
            v.require(a == DIR, "directory cleanup")
        elif pc == SERVICES["_FIO_GetFileSize"][0]:
            self.paths.append(self.string(a))
            return FAIL
        elif pc == STUBS["task_create"]:
            self.tasks += 1
            v.require(d == s["start_registered_task"], "ungated task")
            return 0x200 + self.tasks * 2
        elif pc == SERVICES["call"][0]:
            v.require(self.string(a) == "DisablePowerSave", "unexpected event")
            self.power += 1
        elif pc == STUBS["msleep"]:
            v.require(a in (200, 500), "unexpected callback wait")
            if a == 200 and self.fault == "shutdown":
                self.store(s["ml_shutdown_requested"], 1)
        elif pc != DEBUG:
            raise ValueError(f"unexpected callback service {pc:#x} from {self.cpu.reg_read(UC_ARM_REG_LR):#x}")
        return 0


def run(data, fault=None):
    s = data[2]
    r = context(*data, replay_type=Callbacks)
    r.prepare(s, fault)
    r.call(s["my_big_init_task"], (0,), None, limit=500000)
    r.call(s["magic_is_off"], (), int(bool(fault)))
    v.require(not r.held and r.load(s["ml_started"]) == (not fault), "locks and completion")
    if fault:
        v.require(not r.tasks and not r.power and r.load(s["_hold_your_horses"]) == 1,
                  f"continued startup after {fault}")
        if fault == ("alloc", len(r.allocations)):
            if len(r.allocations) == 2 or [n for _, n in r.allocations[-2:]] == [FRAME, FRAME]:
                v.require(r.freed == [r.allocations[-2][0]], "paired allocation cleanup")
        return
    v.require(r.called == r.init and len(r.init) == 21, "callback order")
    v.require(tuple(r.sems) == SEMAPHORES and r.locks == r.queues == 2 and r.registrations == 1,
              "startup resource set")
    v.require(r.tasks == 15 and not r.power, "successful startup must preserve power policy")
    v.require(r.paths == ["A:/ML", "B:/ML", "B:/ML/SETTINGS/REQUIRE.SET",
                          "B:/ML/SETTINGS/magic.cfg", "B:/ML/MODULES/"], "worker FileIO")
    sizes = [n for _, n in r.allocations]
    v.require(sizes[:2] == [4088, 6128] and sizes.count(FRAME) == 2 and len(sizes) == 21,
              "allocation profile")
    print("PASS: all 21 callbacks, 101 unique properties, 15 task requests,", sum(sizes),
          "requested bytes excluding fonts and allocator overhead")


class Budget(Callbacks):
    """Use ML allocator selection, a real private heap and a simulated AllocateMemory pool."""
    def respond(self, pc, a, b, c, d):
        if pc in (0xfe3f4358, 0xfe3f4388, 0xfe3f3cf8):
            v.require(a == 0x201, "heap lock")
        elif pc == 0xfe3f41d8:
            self.store(a, self.capacity)
            self.store(b, self.left)
        elif pc == 0xfe3f41e0:
            self.store(a, self.left)
        elif pc == 0xfe3f4510:
            v.require(a == FRAME + 32 and self.left >= a, "guarded display allocation")
            self.left -= a
            self.allocations.append((self.top + 16, a - 32))
            self.top += a
            return self.top - a
        elif pc == 0xfe3f4520:
            v.require(a == POOL and not self.freed, "display release")
            self.freed.append(a)
            self.left += FRAME + 32
        else:
            return super().respond(pc, a, b, c, d)
        return 0


def check_pools(data):
    s = data[2]
    for capacity, buffers in ((0xc0000, 0), (0x140000, 1), (0x300000, 2)):
        r = context(*data, replay_type=Budget)
        r.prepare(s, None, real_allocator=True)
        private_heap(r, 0x800000, 0xa0000, 0x201)
        r.capacity = r.left = capacity
        r.call(s["my_big_init_task"], (0,), None, limit=700000)
        ready = buffers == 2
        r.call(s["magic_is_off"], (), int(not ready))
        v.require(len(r.allocations) == buffers and not r.held, "pool selection")
        v.require(r.tasks == 15 * ready and r.load(s["ml_started"]) == ready, "pool outcome")
        v.require(r.left == capacity - ready * 2 * (FRAME + 32), "display pool restored")
        v.require(r.load(s["alloc_total"]) == (1047764 if ready else 10788), "retained bytes")
    print("PASS: linked allocator and stock heap with zero, one and two display buffers available")


if __name__ == "__main__":
    data = inputs()
    check_pools(data)
    run(data)
    for fault in [("alloc", i) for i in range(1, 22)] + [
            ("sem", i) for i in range(1, 16)] + [
            ("lock", 1), ("lock", 2), ("queue", 1), ("queue", 2), "take", "menu", "shutdown"]:
        run(data, fault)
        gc.collect()
    print("PASS: 43 startup faults stopped before task launch and power policy changes")
