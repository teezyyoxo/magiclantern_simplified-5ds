"""Replay the unchanged V9 entry, then optionally rehearse ordinary ML in private RAM."""
import argparse
import gc
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

import test_application as app
import test_dispatch as kernel
import test_dual
import test_identity
from test_services import STACK
from test_worker import COUNT, LIMIT, HEAP
from verify import CORE, STUBS, v
from verify_v9 import PACKAGE, RECORD, RECORD_HASH, inputs, manifest

TABLE, SLOT, CURRENT = 0x2e1000, 0x2e1000 + 2 * 0x54, 0x44f4
LED, OFF, ON = 0xd20b089c, 0xc0003, 0xd0002
SIZE, BASE = 0x4000, STACK - 0x4000
COLD, CREATING, ARMED, RUNNING, PASSED, REJECTED = range(6)
ORDINARY = ("application", "worker", "fonts", "settings", "callbacks", "queues",
            "tasks", "screen", "display", "delivery", "menu", "teardown", "cycles", "dual",
            "interfaces", "integration")


def staged(rom, core, s):
    r = app.machine(rom, core, s)
    cpu = r.cpu
    # A mapped task descriptor and heap metadata, but no display memory,
    # card, filesystem, property service, GUI backend or live scheduler.
    for page in (TABLE, HEAP & ~4095, LED & ~4095):
        cpu.mem_map(page, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.trace = []
    r.allowed = [(BASE, STACK), (0x44e8, 0x44f4), (s["_bss_start"], s["_bss_end"])]
    r.hits = []

    def write(cpu, access, addr, size, value, unused):
        if addr == LED and size == 4:
            r.trace.append(("lamp", value))
            return
        v.require(any(lo <= addr and addr + size <= hi for lo, hi in r.allowed),
                  f"unexpected staged write at {addr:#x}")

    def visit(cpu, pc, size, name):
        r.hits.append(name)
        v.require(name in ("v9_pre_init", "v9_post_init", "v9_worker",
                           "GetFreeMemForMalloc", "eos5ds_startup_admitted"),
                  "unexpected call to " + name)

    cpu.hook_add(UC_HOOK_MEM_WRITE, write)
    for name in ("v9_pre_init", "v9_post_init", "v9_worker", "boot_pre_init_task",
                 "boot_post_init_task", "my_big_init_task", "start_registered_task",
                 "_mem_init", "_find_ml_card", "GetFreeMemForMalloc",
                 "eos5ds_startup_admitted", "ml_gui_main_task"):
        cpu.hook_add(UC_HOOK_CODE, visit, name, begin=s[name], end=s[name])

    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.emu_start(CORE, s["sync_caches"], count=100000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == s["sync_caches"] and
              cpu.reg_read(UC_ARM_REG_SP) == STACK and not r.trace, "inner startup")
    reloc, end = s["_reloc"], s["_bss_end"]
    for lo, hi in ((s["_bss_start"], reloc), (reloc + 0x1e0, end)):
        v.require(not any(cpu.mem_read(lo, hi - lo)), "dirty BSS")
    v.check_relocated(rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c],
                      cpu.mem_read(reloc, 0x1e0), s)

    # Resume at the actual relocated Thumb cstart, including the stores
    # that populate the stock DryOS descriptor on the stack.
    info = STACK - 0x7c
    r.code.append((reloc + 0x140, reloc + 0x1e0))

    def zero(buf, length):
        cpu.mem_write(buf, bytes(length))
        return 0

    def create(buf, entry, arg):
        desc = struct.unpack("<8I", cpu.mem_read(buf, 32))
        v.require(desc == (0x2e8000, 0xe4000, end, app.USER_END - end,
                           app.USER_END, 0x2e8000, 34, 119), "relocated cstart reservation")
        return 0

    r.call((reloc + 0x140) | 1, (), None,
           (STUBS["bzero32"], (info, 0x78), zero),
           (STUBS["create_init_task"], (info, s["my_init_task"], 0), create))
    v.require(r.load(s["ml_reserved_mem"]) == end - CORE, "RAM reservation")
    r.allowed = [(BASE, STACK), (s["ml_used_mem"], s["ml_used_mem"] + 4),
                 (s["v9_report"], s["v9_report"] + 48)]
    return r


def construct(rom, s):
    k = kernel.machine(rom)
    k.cpu.mem_map(TABLE, 4096, UC_PROT_READ | UC_PROT_WRITE)
    k.store(SLOT + 0x40, 0x120003)
    kernel.construct(k, SLOT, s["v9_worker"], s["v9_report"], 0x114000, SIZE, 30)
    # Copy only the descriptor. DryOS chose a different private test stack
    # in the constructor replay. The worker uses Replay.call's stack.
    k.store(SLOT + 0x1c, BASE)
    return bytes(k.cpu.mem_read(SLOT, 0x54))


def exercise(data):
    rom, core, s = data
    r = staged(*data)
    desc = construct(rom, s)
    report, entry = s["v9_report"], s["v9_worker"]
    saved = bytes(r.cpu.mem_read(CORE, s["_bss_end"] - CORE))
    args = (17, 34, 51, 68)

    def launch(used=42, limit=119, hook=0, result=0x82):
        r.cpu.mem_write(CORE, saved)
        r.cpu.mem_write(SLOT, desc)
        r.trace.clear()
        r.hits.clear()
        for address, value in ((COUNT, used), (LIMIT, limit), (kernel.SLOT, hook),
                               (0x467c, TABLE), (CURRENT, SLOT), (HEAP + 8, 512 * 1024),
                               (HEAP + 0x1c, 128 * 1024), (0xdb58, 1), (0xdb5c, 0x41000000)):
            r.store(address, value)

        def canon(*values):
            v.require(r.hits == ["v9_pre_init"] and r.trace == [("lamp", OFF)] and
                      r.load(s["ml_used_mem"]) == s["_bss_end"] - CORE, "pre-init")
            return 0x13579bdf

        def creator(name, *values):
            v.require(r.cpu.mem_read(name, 8) == b"ml_init\0" and
                      r.load(report) == CREATING, "worker name or claim")
            return result

        calls = [(STUBS["init_task"] & ~1, args, canon)]
        requested = not hook and limit == 119 and 0 < used < limit
        if requested:
            calls.append((STUBS["task_create"], (None, 30, SIZE, entry, report), creator))
        r.call(s["my_init_task"], args, 0x13579bdf, *calls)
        v.require(r.hits == ["v9_pre_init", "v9_post_init"], "staged hooks")
        r.call(s["v9_post_init"], (), None)
        expected = ARMED if requested and result and not result & 1 else REJECTED
        v.require(r.load(report) == expected and r.load(kernel.SLOT) == hook and
                  r.trace == [("lamp", OFF)], "creation state or repeated launch")
        r.trace.clear()
        r.hits.clear()
        r.cpu.mem_write(BASE, b"\xa5" * SIZE)

    def run(sleeps, state, changes=None):
        def sleep(ms):
            r.trace.append(("wait", ms))
            if changes and ms in changes:
                for addr, value in changes[ms]:
                    r.store(addr, value)
            return 0

        r.call(entry, (report,), None, *((STUBS["msleep"], (ms,), sleep) for ms in sleeps),
               limit=10000)
        v.require(r.load(report) == state and not r.load(s["ml_started"]) and
                  not r.load(s["ml_gui_running"]) and not r.load(s["mem_sem"]) and
                  r.cpu.mem_read(BASE, 64) == b"\xa5" * 64, "result or guard")
        if state != PASSED:
            v.require(not any(k == "lamp" for k, _ in r.trace), "false success")

    for options in ({"used": 0}, {"used": 119}, {"used": 120}, {"limit": 0},
                    {"limit": 118}, {"limit": 120}, {"hook": 0x1234},
                    *({"result": value} for value in (0, 3, 5, 0xffffffff))):
        launch(**options)
        run([500], REJECTED)
    launch()
    r.call(entry, (0,), None)
    v.require(not r.trace and r.load(report) == ARMED, "bad argument")
    r.store(report, CREATING)
    run([500], CREATING)
    print("PASS: unchanged staged entry, stock cstart, seven launch guards, four creation errors, "
          "bad argument, late publication and duplicate hook")

    faults = [
        (0x467c, 0), (0x467c, TABLE + 1), (0x467c, 0x2e7000), (0x467c, 0xfffffff0),
        (CURRENT, 0), (CURRENT, TABLE - 0x54), (CURRENT, SLOT + 4),
        (CURRENT, TABLE + 119 * 0x54), (SLOT + 0x30, 0), (SLOT + 0x40, 4),
        (SLOT + 12, 0), (SLOT + 16, 0), (SLOT + 28, STACK), (SLOT + 28, BASE - SIZE),
        (SLOT + 32, SIZE - 8), (COUNT, 0), (COUNT, 105), (LIMIT, 120), (kernel.SLOT, 2),
        (s["ml_shutdown_requested"], 1), (HEAP + 8, 0), (HEAP + 8, 0x80000000),
        (HEAP + 0x1c, 128 * 1024 + 1),
    ]
    for fault in faults:
        launch()
        run([500, 4250], REJECTED, {4250: [fault]})
        launch()
        run([500, 4250, 250], REJECTED, {250: [fault]})
    for fault in ((s["ml_used_mem"], 0), (s["ml_reserved_mem"], 0),
                  (s["_tasks_start"] + 4, 0), (s["_tasks_start"] + 12, 8),
                  (s["_tasks_end"] - 8, 0x8008)):
        launch()
        run([500, 4250], REJECTED, {4250: [fault]})
    print(f"PASS: {2 * len(faults)} early/late capacity, ownership, stack and heap faults, "
          "five inventory failures, no false success")

    for early in (False, True):
        launch(used=104)
        if early:
            r.store(report, CREATING)
        run([500, 4250, 250, 600, 300, 600], PASSED, {
            500: [(report, ARMED)] if early else [],
            250: [(COUNT, 50), (HEAP + 0x1c, 0), (0xdb58, 0), (0xdb5c, 0xffffffff)]})
        v.require(r.hits == ["v9_worker", "eos5ds_startup_admitted", "GetFreeMemForMalloc",
                             "eos5ds_startup_admitted", "GetFreeMemForMalloc"], "application path")
        v.require(r.trace == [("wait", 500), ("wait", 4250), ("wait", 250),
                              ("lamp", ON), ("wait", 600), ("lamp", OFF), ("wait", 300),
                              ("lamp", ON), ("wait", 600), ("lamp", OFF)], "status trace")
        values = struct.unpack("<12I", r.cpu.mem_read(report, 48))
        v.require(values[1:4] == (151552, 15, 384 * 1024) and
                  values[5:9] == (1, 0x41000000, 69, 512 * 1024) and
                  values[10:] == (0, 0xffffffff) and SIZE // 2 <= values[4] == values[9] <= SIZE,
                  "snapshot report")
        r.trace.clear()
        run([500], PASSED)
        v.require(r.trace == [("wait", 500)] and r.load(LED) == OFF, "duplicate worker")
    print("PASS: normal and early scheduling, two real ML admission and heap checks, "
          "15 task records, screen metadata only, status off and worker return")


def controls(out, rom_path):
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        for name in ("v9.bin", PACKAGE):
            (dest / name).write_bytes((out / name).read_bytes())
        for name, offsets in (("v9.bin", [0]), (PACKAGE, [-1]), (PACKAGE, [0x100, 0x104]),
                              (PACKAGE, [])):
            f = dest / name
            original = f.read_bytes()
            data = bytearray(original)
            for offset in offsets:
                data[offset] ^= 1
            if not offsets:
                data.pop()
            f.write_bytes(data)
            try:
                inputs(dest, rom_path)
            except ValueError as error:
                v.require(str(error) == name + " digest", "rejection reason")
            else:
                raise ValueError("accepted " + name)
            f.write_bytes(original)
    print("PASS: changed core, altered footer, XOR-neutral edits and truncation rejected")


def stress(data):
    """Give each task one turn as the first to run, then unwind in reverse."""
    from test_integration import integrated
    from test_tasks import WAITS

    names = tuple(WAITS)
    peaks = {}
    baseline = None
    for i in range(len(names)):
        gc.collect()
        order = names[i:] + names[:i]
        r = integrated(data, order=order)
        s = data[2]
        inventory = tuple(r.called), tuple(r.allocations), tuple(r.sems), r.registrations
        if baseline is None:
            baseline = inventory
        v.require(inventory == baseline and r.tasks == len(order) and r.called == r.init,
                  "order-dependent startup")
        r.store(s["ml_shutdown_requested"], 1)
        for name in reversed(order):
            r.advance(name)
            task = r.batch[name]
            buf = bytes(r.cpu.mem_read(task.stack, task.size))
            # Deepest non-sentinel byte. Excludes synthetic service stacks,
            # interrupt frames and work beyond the first wait and shutdown.
            touched = len(buf.lstrip(b"\xa5"))
            v.require(task.exited and buf[:64] == b"\xa5" * 64, "exit guard " + name)
            peaks[name] = max(peaks.get(name, 0), touched)
        v.require(not r.held and not r.capture_lock and not r.pending_words and not r.power,
                  "unbalanced shutdown")
        del r
    print("PASS: 15 rotated launch orders, 225 balanced returns, identical startup inventories")
    print("Deepest observed stack writes in bytes", peaks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--ordinary", action="store_true", help="also rehearse the dormant app in Unicorn")
    parser.add_argument("--gallery", type=Path, help="new folder for emulated frames (requires --ordinary)")
    args = parser.parse_args()
    out = args.out
    if args.gallery and (not args.ordinary or args.gallery.exists()):
        parser.error("--gallery requires --ordinary and a new directory")
    rom, core, image = inputs(out, args.rom)
    raw = (out / RECORD).read_bytes()
    v.require(sha256(raw).hexdigest() == RECORD_HASH and
              (out / "SHA256SUMS").read_bytes() == manifest(out).encode(), "V9 records")
    record = json.loads(raw)
    controls(out, args.rom)
    data = rom, core, record["symbols"]
    for ready in (1, 5, 64, None):
        test_dual.run(data, record["loader"], image, False, ready)
    print("PASS: immediate, delayed, 64th-poll and absent peer in simulated registers")
    exercise(data)
    with tempfile.TemporaryDirectory() as tmp:
        build = Path(tmp)
        (build / "autoexec.bin").write_bytes(image)
        (build / "magiclantern.bin").write_bytes(core)
        (build / "application.json").write_bytes(raw)
        test_identity.run(build, rom)
        if args.ordinary:
            print("Host rehearsal only. Ordinary hooks run instead of the staged entry.", flush=True)
            stress(data)
            for case in ORDINARY:
                cmd = [sys.executable, "-B", Path(__file__).with_name("test_" + case + ".py"),
                       build, args.rom]
                if case == "menu" and args.gallery:
                    cmd.extend(["--gallery", args.gallery])
                subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
