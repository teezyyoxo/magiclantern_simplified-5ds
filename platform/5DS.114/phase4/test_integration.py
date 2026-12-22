"""Connect actual startup requests to the 5DS task constructor in private RAM."""
from unicorn import UC_PROT_READ, UC_PROT_WRITE
from test_application import CORE, USER_END, inputs, replay, v
from test_dispatch import construct, machine
from test_screen import RGB
from test_services import Replay, STACK
from test_tasks import Batch, WAITS
from test_worker import SYMBOLS, TASK, attach_services


class Integrated(Batch):
    def step(self, cpu, pc, size, unused):
        if not hasattr(self, "init"):
            return Replay.step(self, cpu, pc, size, unused)
        return super().step(cpu, pc, size, unused)

    def launch_worker(self):
        _, priority, size, entry, arg = self.launch
        # The kernel copy has its own free list. Only the verified descriptor
        # fields cross this boundary. It cannot schedule or allocate a task.
        # Keep constructor output away from the kernel replay's own stack.
        start, argument = construct(self.kernel, TASK, entry, arg, 0x114000, size, priority)
        self.cpu.mem_write(STACK - size, b"\xa5" * size)
        self.call(start, (argument,), None, limit=500000)
        v.require(self.cpu.mem_read(STACK - size, 64) == b"\xa5" * 64, "worker stack")


def integrated(data, case="ready", *, order=None):
    rom, _, s = data
    r = replay(*data, case, replay_type=Integrated)
    v.require(not hasattr(r, "launch") or case in ("ready", "no button"), "unexpected launch")
    if not hasattr(r, "launch"):
        v.require(case not in ("ready", "no button"), "missing worker")
        return r
    attach_services(r, rom)
    r.kernel = machine(rom)
    r.boot(data)
    reserved = s["_bss_end"] - CORE
    v.require(r.load(s["ml_used_mem"]) == r.load(s["ml_reserved_mem"]) == reserved
              and r.load(s["ml_started"]) and r.load(s["rgb_vram_info"]) == RGB
              and r.load(SYMBOLS["task_dispatch_hook"]) == s["my_task_dispatch_hook"],
              "startup state changed across worker handoff")
    floor = USER_END
    for task in r.batch.values():
        base, size = task.stack, task.size
        v.require(floor <= base and base % 4096 == size % 4096 == 0 and size >= 4096,
                  "overlapping stack or reservation")
        floor = base + size + 4096
        r.kernel.cpu.mem_map(base, size, UC_PROT_READ | UC_PROT_WRITE)
        entry, arg = construct(r.kernel, task.descriptor, s["start_registered_task"],
                               task.record, base, size, r.load(task.record + 8))
        v.require(entry == s["start_registered_task"] and arg == task.record,
                  "task bridge")
        r.cpu.mem_write(base, b"\xa5" * size)
    if order is None:
        order = tuple(WAITS)
    v.require(len(order) == len(WAITS) and set(order) == set(WAITS), "task order")
    for name in order:
        task = r.batch[name]
        r.advance(name)
        v.require(task.entered == 1 and task.wait and
                  r.cpu.mem_read(task.stack, 64) == b"\xa5" * 64, "first wait " + name)
    return r


if __name__ == "__main__":
    r = integrated(inputs())
    print("PASS: linked startup, worker and 15 task frames, first waits,",
          sum(t.size for t in r.batch.values()), "bytes of synthetic task stacks")
