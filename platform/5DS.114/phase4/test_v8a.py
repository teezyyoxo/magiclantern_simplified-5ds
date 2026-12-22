"""Replay the pinned V8a or V8b code with private RAM, a synthetic lamp and no device."""
from pathlib import Path
import struct
import tempfile

from unicorn import UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
import test_application as app
import test_dispatch as dispatch
import test_dual
from test_identity import PRODUCT, VERSION, check_loader
from test_services import STACK
from verify_v8a import CORE, INNER, OUTER, STUBS, SYMBOLS, arguments, inputs, v

LAMP, OFF, ON = 0xd20b089c, 0xc0003, 0xd0002
STATE, ENTRY = INNER["v8a_state"], INNER["v8a_worker"]
SLEEP = STUBS["msleep"]
COLD, CREATING, ARMED, RUNNING, DONE, REJECTED = range(6)


def negative_controls(rom_path, core, image, profile):
    core_name, image_name = f"{profile}.bin", f"5DS-114-{profile}-task.bin"
    # Mutate disposable copies only. The two matching bit flips cancel
    # under XOR and must still fail the pinned digest check.
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)
        task = INNER["_tasks_start"] - CORE
        for name, offsets in ((core_name, [task + 4]), (core_name, [task + 12]),
                              (image_name, [-1]), (image_name, [0x100, 0x104]), (image_name, [])):
            copies = {core_name: bytearray(core), image_name: bytearray(image)}
            for offset in offsets:
                copies[name][offset] ^= 1
            if not offsets:
                copies[name].pop()
            for key, data in copies.items():
                (out / key).write_bytes(data)
            try:
                inputs(out, rom_path, profile)
            except ValueError as error:
                v.require(str(error) == name + " digest", "wrong rejection reason")
            else:
                raise ValueError("accepted altered " + name)
    print("PASS: rejected changed entry, stack, footer, XOR-neutral pair and truncation")


def loader(rom, core, image, symbols):
    bad = [(PRODUCT, struct.pack("<I", 0x80000401)), (PRODUCT, bytes(4)),
           (VERSION, b"1.1.1\0"), (VERSION, b"1.0.4\0"), (VERSION + 5, b"X")]
    for thumb in (False, True):
        for mutation in [None, *bad]:
            check_loader(image, OUTER, rom, thumb, mutation)
    for ready in (1, 5, None):
        test_dual.run((rom, core, symbols), OUTER, image, False, ready)
    print("PASS: ARM/Thumb identity, ten rejects, dual DIGIC wait and transfer")


def setup(rom, core, symbols):
    r = app.machine(rom, core, symbols)
    cpu = r.cpu
    cpu.mem_map(LAMP & ~4095, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.events = []

    def write(cpu, access, addr, size, value, _):
        if addr == LAMP and size == 4:
            r.events.append(("lamp", value))
            return
        v.require(any(lo <= addr and addr + size <= hi for lo, hi in (
            (STACK - 0x4000, STACK), (app.INFO + 8, app.INFO + 16),
            (symbols["_bss_start"], symbols["_bss_end"]))), f"unexpected write at {addr:#x}")

    cpu.hook_add(UC_HOOK_MEM_WRITE, write)
    cpu.reg_write(UC_ARM_REG_SP, STACK)
    cpu.emu_start(CORE, symbols["sync_caches"], count=100000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == symbols["sync_caches"] and
              cpu.reg_read(UC_ARM_REG_SP) == STACK and not r.events, "first sync")
    reloc = symbols["_reloc"]
    v.check_relocated(rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c],
                      cpu.mem_read(reloc, 0x1e0), symbols)
    v.require(not any(cpu.mem_read(reloc + 0x1e0, symbols["_bss_end"] - reloc - 0x1e0)),
              "BSS clear")
    cpu.mem_write(app.INFO, struct.pack("<5I", 0x2e8000, 0xe4000, CORE,
                                        app.USER_END - CORE, app.USER_END))
    r.call(symbols["my_create_init_task"], (app.INFO, STUBS["init_task"], 0x55), None,
           (STUBS["create_init_task"], (app.INFO, symbols["my_init_task"], 0x55), 0))
    v.require(r.load(app.INFO + 8) == symbols["_bss_end"] and
              r.load(app.INFO + 12) == app.USER_END - symbols["_bss_end"] and
              r.load(symbols["ml_reserved_mem"]) == 0x880, "reservation")
    return r


def launch(rom, core, symbols, used=42, limit=119, result=0x82):
    r = setup(rom, core, symbols)
    r.store(0x4644, used)
    r.store(0x46b0, limit)
    args = (0x11, 0x22, 0x33, 0x44)

    def canon(*received):
        v.require(r.events == [("lamp", OFF)] and r.load(STATE) == COLD and
                  r.load(symbols["ml_used_mem"]) == 0x880, "pre-init state")
        return 0x13579bdf

    def create(name, priority, size, entry, arg):
        v.require(r.cpu.mem_read(name, 8) == b"ml_init\0" and
                  r.load(STATE) == CREATING, "task request")
        return result

    calls = [(STUBS["init_task"] & ~1, args, canon)]
    admitted = 0 < used < limit <= 119
    if admitted:
        calls.append((STUBS["task_create"], (None, 30, 0x4000, ENTRY, STATE), create))
    r.call(symbols["my_init_task"], args, 0x13579bdf, *calls)
    r.call(symbols["boot_post_init_task"], (), None)  # cannot launch again
    expected = ARMED if admitted and result and not result & 1 else REJECTED
    v.require(r.load(STATE) == expected and r.events == [("lamp", OFF)], "creator signal")
    r.events.clear()
    return r


def marker(r, entry, arg, profile, early=False):
    symbols = SYMBOLS[profile]
    def delay(ms):
        if early and not r.events:
            v.require(r.load(STATE) == CREATING, "early worker")
            r.store(STATE, ARMED)  # simulate the creator returning during the first yield
        else:
            v.require(r.load(STATE) == (ARMED if not r.events else RUNNING), "worker state")
        r.events.append(("sleep", ms))
        return 0

    r.cpu.mem_write(STACK - 0x4000, b"\xa5" * 0x4000)
    # The 500 ms creation check must still run before the extra V8b sleep.
    # The write hook also catches any attempt to force the lamp off while waiting.
    initial = [500, 4500] if profile == "v8b" else [500]
    calls = [(SLEEP, (None,), delay)] * (len(initial) + 9)
    r.call(entry, (arg,), None, *calls)
    expected = [("sleep", ms) for ms in initial]
    for i, duration in enumerate((150, 150, 450, 450, 150)):
        if i:
            expected.append(("sleep", 150))
        expected.extend([("lamp", ON), ("sleep", duration), ("lamp", OFF)])
    v.require(r.events == expected and r.load(STATE) == DONE and r.load(LAMP) == OFF and
              r.cpu.mem_read(STACK - 0x4000, 64) == b"\xa5" * 64, "worker trace")
    r.call(entry, (arg,), None, (SLEEP, (500,), 0))
    r.call(symbols["boot_post_init_task"], (), None)
    v.require(r.events == expected and r.load(STATE) == DONE, "duplicate marker")


def run(rom, core, image, profile):
    symbols = SYMBOLS[profile]
    loader(rom, core, image, symbols)
    r = launch(rom, core, symbols)
    # Construct the ARM task frame using the stock Thumb constructor on
    # a separate kernel copy with an isolated test stack and free slot.
    kernel = dispatch.machine(rom)
    entry, arg = dispatch.construct(kernel, dispatch.NEXT, ENTRY, STATE, 0x114000, 0x4000, 30)
    r.call(entry, (0,), None)
    v.require(not r.events and r.load(STATE) == ARMED, "bad worker argument")
    marker(r, entry, arg, profile)
    r = launch(rom, core, symbols, used=118)
    r.store(STATE, CREATING)
    marker(r, entry, arg, profile, early=True)
    r = setup(rom, core, symbols)
    r.store(STATE, CREATING)
    r.call(entry, (arg,), None, (SLEEP, (500,), 0))
    v.require(not r.events and r.load(STATE) == CREATING, "late creator")
    wait = 5000 if profile == "v8b" else 500
    print(f"PASS: normal and early worker, {wait} ms before light, two short, two long, one short, off and return")
    for used, limit in ((0, 119), (1, 0), (119, 119), (120, 119), (1, 120)):
        launch(rom, core, symbols, used, limit)
    for result in (0, 3, 5, 0xffffffff):
        r = launch(rom, core, symbols, result=result)
        r.call(entry, (arg,), None, (SLEEP, (500,), 0))
        v.require(not r.events and r.load(STATE) == REJECTED, "failed creation")
    print("PASS: five invalid capacity snapshots, four creation errors, duplicates and missed arm")


if __name__ == "__main__":
    args = arguments()
    rom, core, image = inputs(args.out, args.rom, args.profile)
    negative_controls(args.rom, core, image, args.profile)
    run(rom, core, image, args.profile)
