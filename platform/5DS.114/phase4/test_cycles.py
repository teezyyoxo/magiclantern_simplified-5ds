"""Repeated independent restarts with a fresh CPU and dirty BSS each time."""
import gc

from test_integration import integrated, inputs, v
from test_tasks import WAITS


def cycle(data, case, reverse):
    s = data[2]
    r = integrated(data, case)
    if case != "ready":
        v.require(not hasattr(r, "launch") and not r.load(s["ml_started"]),
                  "launched after " + case)
        return None

    inventory = (tuple(r.called), tuple(r.allocations), tuple(r.sems),
                 r.registrations, r.locks, r.queues, r.tasks,
                 tuple((t.entry, t.record, t.stack, t.size) for t in r.batch.values()))
    v.require(len(r.called) == 21 and r.called == r.init and r.tasks == 15
              and not r.load(s["ml_shutdown_requested"]), "cold boot inventory")
    r.store(s["ml_shutdown_requested"], 1)
    r.call(s["ml_tasks_running"], (), 0)
    for name in (reversed(WAITS) if reverse else WAITS):
        r.advance(name)
        task = r.batch[name]
        v.require(task.exited and r.cpu.mem_read(task.stack, 64) == b"\xa5" * 64,
                  "unbalanced exit " + name)
    r.call(s["my_big_init_task"], (0,), None)
    v.require(not r.held and not r.capture_lock and not r.pending_words and
              not r.power and r.tasks == 15 and r.called == r.init, "late restart")
    return inventory


if __name__ == "__main__":
    data = inputs()
    reference = cycle(data, "ready", False)
    for i, case in enumerate(("occupied", "no GUI", "released", "lost", "full")):
        gc.collect()
        cycle(data, case, False)
        gc.collect()
        v.require(cycle(data, "ready", not (i % 2)) == reference,
                  "different inventory after " + case)
    print("PASS: five rejected starts, six identical cold inventories and 90 balanced exits")
