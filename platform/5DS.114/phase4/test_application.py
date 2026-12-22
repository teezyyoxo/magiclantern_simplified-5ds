"""Replay the audited 5DS application to selected boundaries, without devices."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

from check_application import USER_END, CORE, STUBS, SYMBOLS, v
from test_services import Replay, STACK

INFO = 0x100000


def machine(rom, payload, s, *, clear=False, replay_type=Replay):
    r = replay_type(rom)
    page = CORE & ~4095
    start, end = s["_bss_start"], s["_bss_end"]
    r.cpu.mem_map(page, ((end + 4095) & ~4095) - page)
    r.cpu.mem_map(0, 4096, UC_PROT_READ | UC_PROT_EXEC)
    for section in (0x4000, 0xd000):
        r.cpu.mem_map(section, 4096, UC_PROT_READ | UC_PROT_WRITE)
    r.cpu.mem_write(CORE, payload)
    if not clear:
        r.cpu.mem_write(start, b"\xa5" * (end - start))
    r.code = [(CORE, CORE + len(payload))]
    return r


def replay(rom, payload, s, case, replay_type=Replay):
    from test_screen import RGB, RGB_PIXELS, SLOT, descriptor
    r = machine(rom, payload, s, replay_type=replay_type)
    if "v9_pre_init" in s:
        # Only the ordinary-application rehearsal uses this explicit host
        # redirection. test_v9 runs the staged path without these hooks.
        from unicorn import UC_HOOK_CODE

        def ordinary(cpu, address, size, target):
            cpu.reg_write(UC_ARM_REG_PC, target)

        for when in ("pre", "post"):
            gate = s[f"v9_{when}_init"]
            r.cpu.hook_add(UC_HOOK_CODE, ordinary, s[f"boot_{when}_init_task"],
                           begin=gate, end=gate)
    start, end = s["_bss_start"], s["_bss_end"]
    # Execute the actual ARM entry up to the first cache operation.
    r.cpu.reg_write(UC_ARM_REG_SP, STACK)
    r.cpu.emu_start(CORE, s["sync_caches"], count=100000)
    v.require(r.cpu.reg_read(UC_ARM_REG_PC) == s["sync_caches"] and
              r.cpu.reg_read(UC_ARM_REG_SP) == STACK, "startup cache boundary")
    reloc = s["_reloc"]
    v.require(r.cpu.mem_read(start, reloc - start) == bytes(reloc - start) and
              r.cpu.mem_read(reloc + 0x1e0, end - reloc - 0x1e0) == bytes(end - reloc - 0x1e0),
              "BSS outside relocation")
    if case == "ready":
        v.check_relocated(rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c],
                          r.cpu.mem_read(reloc, 0x1e0), s)

    # Resume separately with a synthetic descriptor. No scheduler or live
    # display is connected. ROM calls below are intercepted before entry.
    r.cpu.mem_write(INFO, struct.pack("<5I", 0x2e8000, 0xe4000, CORE, USER_END - CORE, USER_END))
    r.call(s["my_create_init_task"], (INFO, STUBS["init_task"], 0x55), None,
           (STUBS["create_init_task"], (INFO, s["my_init_task"], 0x55), 0))
    v.require(r.load(INFO + 8) == end and r.load(INFO + 12) == USER_END - end and
              r.load(s["ml_reserved_mem"]) == end - CORE, "DryOS reservation")

    slot, debug = SYMBOLS["task_dispatch_hook"], SYMBOLS["DryosDebugMsg"] & ~1
    occupied = case == "occupied"
    r.store(slot, 0x1234 if occupied else 0)
    args = (0x11, 0x22, 0x33, 0x44)
    hook = 0x1234 if occupied else s["my_task_dispatch_hook"]

    def init(*received):
        v.require(r.load(slot) == hook and r.load(s["ml_used_mem"]) == end - CORE,
                  "pre-init hook and footprint")
        return 0x13579bdf

    def surface(delay):
        r.store(SLOT, RGB + (case == "unaligned"))
        r.store(SLOT - 4, int(case != "released"))
        return 0

    def lost(delay):
        r.store(SYMBOLS["_rgb_vram_info"], 0)
        return 0

    def worker(name, priority, stack, entry, arg):
        r.launch = (name, priority, stack, entry, arg)
        v.require(r.cpu.mem_read(name, 8) == b"ml_init\0" and
                  r.load(s["rgb_vram_info"]) == RGB, "worker and display descriptor")
        return case if isinstance(case, int) else 0x82

    wait = STUBS["msleep"]
    r.store(0x46b0, 119)
    r.store(0x4644, 119 if case == "full" else 42)
    # Run the linked GUI prologue up to its first receive. No button
    # event is needed to distinguish a running GUI from a missing hook.
    if not occupied and case != "no GUI":
        r.store(SYMBOLS["gui_main_struct"] + 0x30, 0x102)
        r.pending = deque([(SYMBOLS["gui_init_end"] & ~1, (), 0)])
        r.cpu.emu_start(s["ml_gui_main_task"], s["msg_queue_receive"], count=200)
        v.require(not r.pending and r.cpu.reg_read(UC_ARM_REG_PC) == s["msg_queue_receive"]
                  and r.load(s["ml_gui_running"]) == 1 and not r.load(s["ml_gui_initialized"]),
                  "GUI readiness before first event")
    r.cpu.mem_map(RGB & ~4095, 4096, UC_PROT_READ)
    r.cpu.mem_write(RGB, descriptor(RGB, 0 if case == "no bitmap" else RGB_PIXELS))
    if case not in ("no GUI", "no button"):
        r.store(s["ml_gui_initialized"], 1)
    calls = [] if occupied else [(debug, (0, 15), 0)]
    calls += [(STUBS["init_task"] & ~1, args, init)]
    if not occupied:
        calls += [(debug, (50, 3), 0)] * 2
        calls += [(wait, (100,), 0 if case == "no surface" else surface)]
        if case in ("no surface", "unaligned", "no bitmap", "released"):
            calls += [(wait, (100,), 0)] * 49
        else:
            if case in ("no button", "no GUI"):
                calls += [(wait, (50,), 0)] * 50
            calls += [(wait, (50,), lost if case == "lost" else 0)]
            if case not in ("lost", "no GUI", "full"):
                calls += [(STUBS["task_create"], (None, 30, 0x4000, s["my_big_init_task"], 0), worker)]
    r.call(s["my_init_task"], args, 0x13579bdf, *calls, limit=8000)
    v.require(r.load(slot) == hook and not r.load(s["ml_started"]), "post-init state")
    r.call(s["magic_is_off"], (), int(case not in ("ready", "no button")))
    for mode in ("movie", "photo"):
        r.call(s["get_digic_iso_gain_" + mode], (), 1024)
    return r


def inputs():
    build = Path(sys.argv[1])
    rom = Path(sys.argv[2]).read_bytes()
    record = json.loads((build / "application.json").read_text())
    payload = (build / "magiclantern.bin").read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sha256(payload).hexdigest() == record["sha256"], "ROM and audited core")
    return rom, payload, record["symbols"]


if __name__ == "__main__":
    data = inputs()
    for case in ("ready", "no button", "occupied", "no GUI", "no surface",
                 "no bitmap", "unaligned", "released", "lost", "full", 0, 3, 5):
        replay(*data, case)
    print("PASS: relocation, reservation, hook, GUI readiness, bounded display wait, "
          "ml_init creation failures, Canon return and neutral gain")
