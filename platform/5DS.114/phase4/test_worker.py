"""Execute the ordinary 5DS ml_init worker with synthetic OS boundaries."""
import gc
import struct

from unicorn import UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE

from check_platform import VENEERS
from services import SERVICES
from test_application import inputs, machine, STUBS, SYMBOLS, v
from test_services import FAIL, Replay

TABLE, TASK, NAME, DIR = 0x104000, 0x1040a8, 0x103000, 0x107000
COUNT, LIMIT = 0x4644, 0x46b0
SEM = 0x82
CREATE = VENEERS["create_named_semaphore"][0]
TAKE = VENEERS["take_semaphore"][0]
GIVE = VENEERS["give_semaphore"][0]
HEAP = 0x22bdc
DEBUG = SYMBOLS["DryosDebugMsg"] & ~1


def expect_name(r, text, result):
    def check(addr, *args):
        value = text.encode() + b"\0"
        v.require(r.cpu.mem_read(addr, len(value)) == value, f"expected {text}")
        return result
    return check


def context(rom, payload, s, replay_type=Replay):
    r = machine(rom, payload, s, clear=True, replay_type=replay_type)
    rx = UC_PROT_READ | UC_PROT_EXEC
    r.cpu.mem_map(0x1000, 0x3000, rx)
    r.cpu.mem_map(0x80000000, 0xe000, rx)
    r.cpu.mem_map(0x22000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_write(0, rom[0xe9a0e8:0xe9a0e8 + 0x3cea])
    r.cpu.mem_write(0x80000800, rom[0xe9ddd4:0xeaa720])
    # FileIO path formatting uses ML snprintf and Canon's formatter.
    r.code += [(0x1d70, 0x1d74), (0x8000704c, 0x80007290)]
    r.cpu.mem_write(NAME, b"ml_init\0")
    for addr, value in ((0x467c, TABLE), (COUNT, 42), (LIMIT, 119),
                        (SYMBOLS["current_task"], TASK), (TASK + 0x30, TASK),
                        (TASK + 0x24, NAME), (TASK + 0x40, 0x120003)):
        r.store(addr, value)
    return r


def intercept(r, addresses):
    # Keep the real coordinator and all other linked ML code executable.
    # Each listed entry must match the next expected call in Replay.step.
    for pc in set(addresses):
        for lo, hi in r.code:
            if lo <= pc < hi:
                r.code.remove((lo, hi))
                r.code.extend([(lo, pc), (pc + 4, hi)])
                break


def records(r, s, kind):
    return [struct.unpack("<5I", r.cpu.mem_read(p, 20))
            for p in range(s["_" + kind + "_start"], s["_" + kind + "_end"], 20)]


def probe(r, dirs, files, null=False):
    calls = []
    for drive in "AB":
        found = drive in dirs
        handle = DIR if found else (0 if null else FAIL)
        calls.append((SERVICES["_FIO_FindFirstEx"][0], (None,),
                      expect_name(r, drive + ":/ML", handle)))
        if found:
            calls.append((SERVICES["FIO_FindClose"][0], (DIR,), 0))
    if dirs == "AB":
        for drive in "AB":
            result = 0 if drive in files else FAIL
            calls.append((SERVICES["_FIO_GetFileSize"][0], (None,),
                          expect_name(r, drive + ":/AUTOEXEC.BIN", result)))
    return calls


def worker(data, *, dirs="B", files="", require=False, pressed=False, sem=SEM,
           bad=None, null=False, late=False, fail_task=None, fonts=True, font_io=None,
           shutdown=None, error=5):
    # test_fonts supplies a machine with buffers and the expected FileIO calls.
    r = context(*data) if font_io is None else font_io[0]
    s = data[2]
    inits = records(r, s, "init_funcs")
    tasks = records(r, s, "tasks")
    boundaries = ("_ml_cbr_init", "menu_init", "debug_init",
                  "config_load", "debug_init_stuff")
    if font_io is None:
        boundaries += ("_load_fonts",)
    intercept(r, [s[k] for k in boundaries] + [entry for _, entry, *_ in inits])
    if pressed:
        r.call(s["_disable_ml_startup"], (), None)
    if bad:
        r.store(*bad)

    def finish(started=False):
        r.call(s["my_big_init_task"], (0,), None, *calls, limit=530000 if font_io else 30000)
        r.call(s["magic_is_off"], (), int(not started))
        v.require(r.load(s["ml_started"]) == started, "worker completion")
        v.require(r.load(s["_hold_your_horses"]) == (not started),
                  "configuration barrier")
        # Run each accepted DryOS entry separately. Failure must leave no
        # path into the task body. Successful release preserves its argument.
        if accepted:
            intercept(r, [entry for _, entry, *_ in tasks])
        for i in range(accepted):
            _, entry, _, _, arg = tasks[i]
            params = (s["_tasks_start"] + 20 * i,)
            expected = [(entry, (arg,), 0)] if started else []
            r.call(s["start_registered_task"], params, None, *expected)

    accepted = 0
    calls = []
    if bad:
        return finish()
    calls.append((CREATE, (None, 1), expect_name(r, "mem_sem", sem)))
    if not sem or sem & 1:
        finish()
        v.require(not r.load(s["mem_sem"]), "invalid memory semaphore retained")
        return
    calls += probe(r, dirs, files, null)
    selected = files if dirs == "AB" else dirs
    if len(selected) != 1:
        return finish()
    calls.append((SERVICES["_FIO_GetFileSize"][0], (None,),
                  expect_name(r, selected + ":/ML/SETTINGS/REQUIRE.SET", 0 if require else FAIL)))
    if require != pressed:
        calls.append((SERVICES["SetHPTimerAfterNow"][0], (1000, None, None, 1), 2))
        finish()
        v.require(r.load(s["_set_at_startup"]) == require and not r.load(s["first_task"]),
                  "SET bypass")
        return

    def after_config():
        if late:
            r.store(COUNT, 105)
        return 0

    if font_io is None:
        calls.append((s["_load_fonts"], (), int(fonts)))
    else:
        calls.extend(font_io[1])
    if not fonts:
        return finish()
    calls += [(s[k], (), 0) for k in ("_ml_cbr_init", "menu_init", "debug_init")]
    for name, entry, *_ in inits:
        calls += [(DEBUG, (50, 3, None, name, entry), 0), (entry, (), 0)]
    calls += [(STUBS["msleep"], (200,), 0), (s["config_load"], (), after_config),
              (s["debug_init_stuff"], (), 0)]
    if late:
        return finish()
    def cancel(*args):
        r.store(s["ml_shutdown_requested"], 1)
        return 2

    for i, (name, entry, priority, size, arg) in enumerate(tasks):
        params = (name, priority, size, s["start_registered_task"], s["_tasks_start"] + 20 * i)
        result = cancel if shutdown == i else error if fail_task == i else 0x100 + i * 2
        calls.append((STUBS["task_create"], params, result))
        if fail_task != i:
            accepted += 1
        if fail_task == i or shutdown == i:
            return finish()
    calls.append((STUBS["msleep"], (500,), cancel if shutdown == "wait" else 0))
    if shutdown == "wait":
        return finish()
    calls.append((SERVICES["call"][0], (None,), expect_name(r, "DisablePowerSave", 0)))
    finish(True)
    v.require(r.load(s["first_task"]) == TABLE and r.load(s["_set_at_startup"]) == require,
              "task array and SET policy")


def test_worker(data):
    for args in (dict(), dict(dirs="A", pressed=True, require=True),
                 dict(dirs="AB", files="B"), dict(dirs="AB", files="A"),
                 dict(dirs="AB", files="AB"), dict(dirs="AB"), dict(dirs="", null=True),
                 dict(dirs=""), dict(pressed=True), dict(require=True), dict(late=True),
                 dict(fonts=False),
                 dict(shutdown=6), dict(shutdown="wait")):
        worker(data, **args)
        gc.collect()
    for i in range(15):
        worker(data, fail_task=i, error=(0, 3, 5)[i % 3])
        gc.collect()
    for err in (0, 3, 5):
        worker(data, sem=err)
    for bad in ((COUNT, 105), (COUNT, 120), (LIMIT, 0), (LIMIT, 120),
                (0x467c, 0), (0x44f4, 0), (0x44f4, TASK + 4),
                (TASK + 0x30, TABLE), (TASK + 0x40, 0), (TASK + 0x40, 4)):
        worker(data, bad=bad)
        gc.collect()
    # A task scheduled before the final launch should sleep, then either
    # return on cancellation or forward the original argument on release.
    for release in (False, True):
        r, s = context(*data), data[2]
        record = s["_tasks_start"]
        _, entry, *_ = records(r, s, "tasks")[0]
        r.store(record + 16, NAME)
        intercept(r, (entry,))

        def wake(ms):
            r.store(s["_hold_your_horses"] if release else s["ml_shutdown_requested"],
                    0 if release else 1)
            return 0

        calls = [(STUBS["msleep"], (20,), wake)]
        if release:
            calls.append((entry, (NAME,), 0))
        r.call(s["start_registered_task"], (record,), None, *calls)
    print("PASS: linked worker, task table, capacity, memory semaphore, CF/SD, SET policy, "
          "21 callbacks, all 15 partial failures, shutdown, early scheduling and release")


def private_heap(r, pool, size, lock):
    # Run stock 5DS heap initialization and its malloc/free on private RAM.
    r.cpu.mem_map(pool, size, UC_PROT_READ | UC_PROT_WRITE)
    r.code += [(0xfe52bd10, 0xfe52bd6c), (0x80005cec, 0x80005e1a),
               (0xfe3f4218, 0xfe3f421c), (0xfe3f401c, 0xfe3f4020)]
    r.call(0x80005ced, (HEAP, pool, size, 8, 2), 0)
    r.store(HEAP + 0x24, lock)


def test_allocator(data):
    r = context(*data)
    s = data[2]
    alloc, free = s["__mem_malloc"], s["__mem_free"]
    request = (64, 0, NAME, 21)
    # No lock, no access to an allocation header or any pool.
    r.call(alloc, request, 0)
    r.call(free, (0xdead0000,), None)
    for err in (0, 3, 5, SEM):
        r.call(s["_mem_init"], (), int(err == SEM),
               (CREATE, (None, 1), expect_name(r, "mem_sem", err)))
    r.call(s["_mem_init"], (), 1)
    r.call(alloc, (0x7fffffff, 0, NAME, 21), 0)
    r.call(alloc, request, 0, (TAKE, (SEM, 0), 9))
    r.call(free, (0xdead0000,), None, (TAKE, (SEM, 0), 11))
    # Use real 5DS heap code and ML bookkeeping in a private 640 KiB arena.
    pool, size, lock = 0x500000, 0xa0000, 0x201
    private_heap(r, pool, size, lock)
    take, give = (TAKE, (SEM, 0), 0), (GIVE, (SEM,), 0)
    heap_take = (0xfe3f4358, (lock, 0), 0)
    heap_give = (0xfe3f4388, (lock,), 0)
    heap_release = (0xfe3f3cf8, (lock,), 0)
    ptr = pool + 8 + 16 + 16
    r.call(alloc, request, ptr, take, heap_take, heap_give, give, limit=5000)
    v.require(r.load(s["alloc_total"]) == 64 and r.load(s["alloc_total_with_memcheck"]) == 96
              and r.cpu.mem_read(ptr + 64, 16) == b"\xa5" * 16, "ML guard and accounting")
    r.cpu.mem_write(ptr, bytes(range(64)))
    r.call(free, (ptr,), None, take, heap_take, heap_release, give, limit=5000)
    v.require(r.load(s["alloc_total"]) == r.load(s["alloc_total_with_memcheck"]) ==
              r.load(HEAP + 0x1c) == 0 and r.load(pool + 8) == size - 8, "heap restored")

    # Exercise fio_malloc's DMA + temporary request before ml_started. Only
    # AllocateMemory may serve it. The shooting pool must not be queried.
    dma = 0x40500000
    r.cpu.mem_map(dma, 0x6000, UC_PROT_READ | UC_PROT_WRITE)

    def report(total, available):
        r.store(total, 0x400000)
        r.store(available, 0x300000)
        return 0

    def largest(out):
        r.store(out, 0x100000)
        return 0

    info = (0xfe3f41d8, (None, None), report)
    region = (0xfe3f41e0, (None,), largest)
    # Largest glyph table in the startup font set, plus ML's guards.
    for result in (0, 5, dma):
        expected = dma + 16 if result == dma else 0
        r.call(alloc, (20480, 3, NAME, 22), expected, take, info, region,
               (0xfe3f43f0, (20512,), result), give, limit=10000)
        v.require(r.load(s["alloc_total"]) == (20480 if expected else 0), "DMA accounting")
    r.call(free, (dma + 16,), None, take, (0xfe3f44c8, (dma,), 0), give, limit=5000)
    v.require(r.load(s["alloc_total"]) == r.load(s["alloc_total_with_memcheck"]) == 0,
              "DMA accounting restored")
    r.store(HEAP + 0x1c, size + 1)
    r.call(s["GetFreeMemForMalloc"], (), 0)
    # Run the low-RAM GetMemoryInformation veneer with the stock invalid
    # descriptor sentinel. It can return without writing either output.
    r.cpu.mem_map(0x5000, 0x1000, UC_PROT_READ | UC_PROT_WRITE)
    r.store(0x5840, 5)
    r.code += [(0xfe3f41d8, 0xfe3f41dc), (0xf94, 0xfae)]
    r.call(s["GetFreeMemForAllocateMemory"], (), 0)
    r.call(alloc, request, 0, take, give, limit=20000)
    print("PASS: semaphore errors, stock heap release, startup DMA allocation, invalid pool reports")


if __name__ == "__main__":
    data = inputs()
    test_allocator(data)
    test_worker(data)
