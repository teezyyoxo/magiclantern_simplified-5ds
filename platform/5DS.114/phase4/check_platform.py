"""Cross-check the 5DS.114 application objects against local stock ROM1.

Only static checks. No firmware routine is executed.
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from verify import v
from services import DMA, SERVICES

ROM_BASE = 0xfe000000
ENGINE_WRITERS = {"EngDrvOut", "_EngDrvOut", "engio_write", "_engio_write",
                  "vignetting_init", "lv_img_init", "edmac_get_pointer", "edmac_get_state"}
# ARM veneer, Thumb destination, example stock BLX if traced.
VENEERS = {
    "create_named_semaphore": (0xfe3f44d0, 0x18c1, None),
    "take_semaphore": (0xfe3f44e0, 0x19b7, 0xfe461738),
    "give_semaphore": (0xfe3f4480, 0x1a2f, 0xfe461752),
    "msg_queue_create": (0xfe3f4460, 0x2f85, 0xfe12b2a8),
    "msg_queue_post": (0xfe3f4490, 0x31a1, 0xfe12b1be),
    "msg_queue_receive": (0xfe3f4498, 0x304d, 0xfe12b210),
    "CreateRecursiveLock": (0xfe3f4318, 0x2307, None),
    "AcquireRecursiveLock": (0xfe3f4328, 0x32bd, 0xfe45a2ac),
    "ReleaseRecursiveLock": (0xfe3f4330, 0x338b, 0xfe45a2e6),
}
# Thumb function pointers include bit 0. Data symbols do not.
SYMBOLS = {
    "firmware_entry": 0xfe0a0000,
    "task_dispatch_hook": 0x46ec, "task_trampoline": 0x80001723,
    "current_task": 0x44f4, "DryosDebugMsg": 0x269,
    "vsnprintf": 0x1d70,
    "gui_main_struct": 0x4b80, "gui_main_task": 0xfe12b1f1,
    "gui_init_end": 0xfe461729, "SetGUIRequestMode": 0xfe480075,
    "_rgb_vram_info": 0xdb5c, "bmp_vram_info": 0xdb60, "XimrExe": 0xfe268b15,
    "malloc_info": 0xfe3339e9, "sysmem_info": 0xfe333a81,
    "gui_task_list": 0xda6c, "LiveViewApp_dialog": 0xff30,
    "PlayMain_handler": 0xfe4250cf, "PlayMovieGuideApp_handler": 0xfe307a03,
    "ShootOlcApp_handler": 0xfe68e57d,
}


def check_objects(build, rom):
    # REQUIRE.SET is ML state even on a port without preset menus.
    cfg = v.tool("nm", "-S", "--defined-only", build / "config.o")
    v.require(any(row.split()[1:] == ["00000004", "B", "_set_at_startup"]
                  for row in cfg.splitlines()), "SET startup flag storage")
    symbols = {}
    for line in v.tool("nm", "--defined-only", build / "stubs.o").splitlines():
        address, _, name = line.split(maxsplit=2)
        symbols[name] = int(address, 16)
    for name, expected in SYMBOLS.items():
        v.require(symbols.get(name) == expected, name)
    v.require(struct.unpack_from("<9I", rom, 0xa0108) == (
        0xfee9a0e8, 0, 0x3cea, 0xfee9ddd4, 0x80000800, 0x8000d14c,
        0xfeeaa720, 0x4000, 0x1a770), "DryOS copy ranges")
    for pc, name in ((0x80000b7c, "current_task"), (0x80000b84, "task_dispatch_hook"),
                     (0x8000265c, "task_dispatch_hook"), (0x800019b8, "task_trampoline")):
        v.require(v.word(rom, 0xe9ddd4 + pc - 0x80000800) == symbols[name], name + " literal")
    v.require(v.word(rom, 0xeaa720 + symbols["task_dispatch_hook"] - 0x4000) == 0,
              "initial hook slot")
    v.require(struct.unpack_from("<II", rom, 0xea43ac) == (0xe51ff004, 0xfe0f782d),
              "initial context veneer")
    v.require(struct.unpack_from("<II", rom, 0xe9a0e8 + symbols["vsnprintf"]) ==
              (0xe51ff004, 0x8000704d), "vsnprintf veneer")
    v.require(v.decode_thumb(rom, 0xea4858, 0x80007284) == ("blx", 0x80006fcc)
              and struct.unpack_from("<II", rom, 0xea45a0) == (0xe51ff004, symbols["uart_printf"])
              and rom.startswith(b"!!! ERROR !!!\n\0", 0xea4c54), "console diagnostic")
    v.require(v.word(rom, 0x4657c4) == 0x1b570, "console stream")
    v.require(rom.startswith(b"DisablePowerSave\0", 0x112510) and
              struct.unpack_from("<H", rom, 0x112174)[0] == 0xa0e6 and
              v.word(rom, 0x465968) == 0x5394 and
              v.decode_thumb(rom, 0x4658c2, 0xfe4658c2) == ("bl", 0xfe304eea),
              "event procedure lookup and startup caller")
    for pc, target in ((0xfe465794, 0xfe127850), (0xfe46579c, 0xfe1277d4)):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("bl", target),
                  f"console call at {pc:#x}")
    v.require("_prop_request_change" not in symbols, "property writes must stay disabled")
    # Check the actual consumers as well as the bindings. Old, unlinked
    # bootflags.o files may still exist in an incremental build directory.
    card_objects = [build / name for name in ("debug.o", "init.o", "fio-ml.o")]
    imports = {line.split()[-1] for line in v.tool("nm", "-u", *card_objects).splitlines()
               if line.split() and line.split()[0] == "U"}
    v.require({"_FIO_FindFirstEx", "_FIO_GetFileSize", "_FIO_OpenFile"} <= imports,
              "card file services")
    forbidden = {"bootflag_write_bootblock", "sd_device", "cf_device",
                 "cf_device_ptr", "fsuDecodePartitionTable"}
    v.require(forbidden.isdisjoint(imports | symbols.keys()), "raw card bootblock access")
    fio = {row.split()[-1] for row in v.tool("nm", build / "fio-ml.o").splitlines() if row.split()}
    v.require({"_find_ml_card", "get_ml_card", "get_shooting_card"} <= fio and
              {"card_menus", "card_force_type", "prop_request_change"}.isdisjoint(fio),
              "read-only card selection")
    v.require(v.word(rom, 0x64ab14) == 0xfe64a9f9 and v.word(rom, 0x64ab18) == 0xfc64
              and rom.startswith(b"CancelDateTimer\0", 0x64ab64), "MenuMain date timer")
    for pc, target in ((0xfe52b722, 0xfe50f32e), (0xfe52b77c, 0xfe50f32e),
                       (0xfe52b73c, 0xfe52b63e), (0xfe52b7a2, 0xfe52b63e)):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("bl", target),
                  f"high-precision timer call at {pc:#x}")
    v.require(v.decode_thumb(rom, 0x50f32e, 0xfe50f32e) == ("b.w", 0xfe305624)
              and v.word(rom, 0x3057a8) == 0xc0242000, "timer counter source")
    v.require(v.word(rom, 0x46117c) == 0x22918 and v.word(rom, 0x461180) == 0xfe460eab
              and rom.startswith(b"[RTC] LoadCalenderFromRTC ", 0x461194), "RTC reader")
    for pc, kind, target in ((0xfe460fb2, "blx", 0xfe3f44e8),
                             (0xfe460fc0, "bl", 0xfe45efe8),
                             (0xfe460ec8, "blx", 0xfe3f44e8)):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == (kind, target),
                  f"RTC call at {pc:#x}")
    for pc in (0xfe0a5ac6, 0xfe11207e):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("b.w", SERVICES["_prop_cleanup"][0]),
                  f"property cleanup tail call at {pc:#x}")
    pc = 0xfe0f1a5e
    v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("b.w", SERVICES["GUI_Control"][0]),
              "GUI_Control tail call")
    for name, (entry, callers) in SERVICES.items():
        v.require(symbols.get(name) == entry | 1, name + " Thumb entry")
        for pc in callers:
            v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("bl", entry),
                      f"{name} stock call at {pc:#x}")
    for name, (address, target, caller) in {**VENEERS, **DMA}.items():
        v.require(symbols.get(name) == address, name)
        words = struct.unpack_from("<II", rom, address - ROM_BASE)
        v.require(words == (0xe51ff004, target), name + " ARM veneer")
        if caller:
            v.require(v.decode_thumb(rom, caller - ROM_BASE, caller) == ("blx", address),
                      name + " stock caller")
    for pc, target in ((0xfe12b1fe, symbols["gui_init_end"] & ~1),
                       (0xfe45cf8e, symbols["XimrExe"] & ~1),
                       (0xfe333a0a, 0xfe4c3e60), (0xfe2fd95e, 0xfe4683d4)):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("bl", target),
                  f"stock Thumb call at {pc:#x}")

    # Settings are local caches. Only the dispatcher needs Canon services.
    v.require(not v.tool("nm", "-u", build / "cfn.o").strip(), "unexpected settings imports")
    prop_imports = {line.split()[-1] for line in v.tool("nm", "-u", build / "property.o").splitlines()}
    v.require({"prop_register_slave", "_prop_cleanup"} <= prop_imports and
              "_prop_request_change" not in prop_imports, "read-only property services")

    engine = {line.split()[-1] for line in
              v.tool("nm", "-g", build / "edmac-readonly.o").splitlines()}
    v.require(engine == {"edmac_get_flags", "edmac_get_length", "edmac_get_address",
                         "shamem_read"}, "unexpected EDMAC API or imports")
    gain = {line.split()[-1] for line in
            v.tool("nm", "--defined-only", "-g", build / "lv-img-engio.o").splitlines()}
    v.require(gain == {"get_digic_iso_gain_movie", "get_digic_iso_gain_photo",
                       "gain_to_ev_scaled"}, "unexpected image controls")
    debug = {line.split()[-1] for line in v.tool("nm", build / "debug.o").splitlines()}
    v.require(ENGINE_WRITERS.isdisjoint(debug | symbols.keys()), "ENGIO register writes")

    # No ENGIO or recording-buffer dependencies in the read-only providers.
    for obj, expected in (
        ("fps-readonly.o", {"is_movie_mode", "lv", "lens_info", "raw2shutterf",
                            "roundf", "video_mode_fps_x100"}),
        ("recording-guard.o", {"__recording", "__recording_custom"}),
    ):
        imports = {line.split()[-1] for line in v.tool("nm", "-u", build / obj).splitlines()}
        v.require(imports - {"__aeabi_f2iz", "__aeabi_fdiv"} == expected, obj + " imports")


def check_dialogs(rom, values):
    # Thumb literal loads of R2 followed by BL CreateDialogBox.
    for offset, call, handler in (
        (0x4263c0, 0x4263cc, SYMBOLS["PlayMain_handler"]),
        (0x307cfc, 0x307d08, SYMBOLS["PlayMovieGuideApp_handler"]),
        (0x68ec58, 0x68ec64, SYMBOLS["ShootOlcApp_handler"]),
        (0x395c9a, 0x395ca4, int(values["WINSYS_LIVEVIEW_HANDLER"], 0)),
    ):
        op = struct.unpack_from("<H", rom, offset)[0]
        pool = ((offset + 4) & ~3) + (op & 255) * 4
        v.require(op >> 8 == 0x4a and v.word(rom, pool) == handler and handler & 1,
                  f"dialog callback at {offset:#x}")
        v.require(v.decode_thumb(rom, call, ROM_BASE + call) == ("bl", 0xfe48ccfa),
                  f"CreateDialogBox at {call:#x}")
    v.require(v.word(rom, 0x48d160) == int(values["WINSYS_DIALOG_CONTROLLER"], 0),
              "dialog controller")
    src, base, end = struct.unpack_from("<III", rom, 0xa0120)
    v.require((src, base, end) == (0xfeeaa720, 0x4000, 0x1a770), "GUI initialized data")
    for addr, key, label in ((0xda7c, "CONTROLLER", b"CtrlMan"),
                             (0xda9c, "DIALOG", b"DIALOG"),
                             (0xdbd8, "WINDOW", b"Window Instance")):
        ptr = v.word(rom, src - ROM_BASE + addr - base)
        v.require(ptr == int(values[f"WINSYS_{key}_SIGNATURE"], 0) and
                  rom.startswith(label + b"\0", ptr - ROM_BASE), key + " signature")


def check_mirror(rom, values):
    slot = int(values["ENGIO_MIRROR_SLOT"], 0)
    base = int(values["ENGIO_MIRROR_BASE"], 0)
    size = int(values["ENGIO_MIRROR_SIZE"], 0)
    label, address, length = struct.unpack_from("<III", rom, 0xa09af8)
    v.require(rom.startswith(b"ENGINE_MIRROR\0", label - ROM_BASE) and
              address == base == v.word(rom, 0x43ffd8) and length == size == 0x60000,
              "engine mirror descriptor")
    v.require(slot == v.word(rom, 0x4166e0) and v.word(rom, 0xeaa720 + slot - 0x4000) == 0,
              "initial engine mirror slot")
    for pc, target in ((0xfe0f5b16, 0xfe4165d4), (0xfe21dc74, 0xfe416614),
                       (0xfe21dcf6, 0xfe416646), (0xfe21dd0a, 0xfe416620)):
        v.require(v.decode_thumb(rom, pc - ROM_BASE, pc) == ("bl", target),
                  f"mirror call at {pc:#x}")
    v.require(v.word(rom, 0x21df08) == 0xfea35354, "EDMAC table")
    for bank, first, start in ((0x4000, 0, 25), (0x26000, 7, 31)):
        for index, count, offset in ((first, 7, 0), (start, 6, 0x800)):
            for n in range(count):
                record = 0xa35354 + 12 * (index + n)
                v.require(v.word(rom, record + 4) == 0xd0000000 + bank + offset + n * 256,
                          f"EDMAC record {index + n}")


def check_tables(rom):
    header = Path(__file__).resolve().parents[1] / "consts.h"
    macros = v.tool("gcc", "-E", "-dM", "-x", "c", header)
    values = {parts[1]: parts[2] for parts in map(str.split, macros.splitlines())
              if len(parts) == 3 and parts[0] == "#define"}
    v.require(int(values["MALLOC_STRUCT_ADDR"], 0) == 0x22bdc, "allocator base")
    for key, literal in (("DRYOS_TASK_TABLE", 0x19a4), ("DRYOS_TASK_LIMIT", 0x19a8),
                         ("DRYOS_TASK_COUNT", 0x19b4)):
        v.require(int(values[key], 0) == v.word(rom, 0xe9ddd4 + literal - 0x800), key)
    v.require(struct.unpack_from("<H", rom, 0xee33e)[0] ==
              0x2000 | int(values["DRYOS_TASK_MAX"], 0), "stock task capacity")
    v.require(struct.unpack_from("<II", rom, 0x3f41d8) == (0xe51ff004, 0xf95),
              "memory information veneer")
    check_dialogs(rom, values)
    check_mirror(rom, values)
    table = int(values["GMT_FUNCTABLE"], 0)
    v.require(table == 0xfe743808 and int(values["GMT_NFUNCS"], 0) == 7, "GUI table")
    v.require(struct.unpack_from("<7I", rom, table - ROM_BASE) == (
        0xfe12b53b, 0xfe12b801, 0xfe12b867, 0xfe12b89b,
        0xfe12b8ed, 0xfe12b8f5, 0xfe12b8fb), "GUI function pointers")
    for i in range(4):
        pos = 0xa09b64 + i * 12
        label, address, size = struct.unpack_from("<III", rom, pos)
        name = f"IMG_VRAM{i + 1}"
        v.require(rom.startswith(name.encode() + b"\0", label - ROM_BASE), name + " label")
        expected = int(values[f"YUV422_LV_BUFFER_{i + 1}"], 0)
        v.require(address == expected and size == 0x3f4800, name + " allocation")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: check_platform.py BUILD ROM1")
    rom = Path(sys.argv[2]).read_bytes()
    v.require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == v.ROM_HASH, "ROM1 identity")
    check_objects(Path(sys.argv[1]), rom)
    check_tables(rom)
    print(f"PASS: {len(SYMBOLS) + len(VENEERS)} platform and {len(SERVICES) + len(DMA)} service symbols, stock calls, "
          "allocator and GUI constants, 4 VRAM records and provider imports")
