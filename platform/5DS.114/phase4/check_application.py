"""Audit the ordinary EOS 5DS 1.1.4 application and loader, offline only."""
from functools import reduce
from hashlib import sha256
import json
import operator
from pathlib import Path
import struct
import sys
import tempfile

from check_platform import ENGINE_WRITERS, SYMBOLS
from services import SERVICES
from verify import CORE, STUBS, v

USER_END = 0x2e0df4
REPLAY = ("_bss_start", "_bss_end", "_reloc", "sync_caches", "my_bzero32",
          "my_create_init_task", "my_pre_cstart_func", "my_init_task",
          "my_task_dispatch_hook", "my_big_init_task", "ml_used_mem", "ml_reserved_mem",
          "ml_gui_initialized", "rgb_vram_info", "get_digic_iso_gain_movie",
          "get_digic_iso_gain_photo", "ml_gui_running", "magic_is_off", "ml_started",
          "ml_gui_main_task", "msg_queue_receive", "_disable_ml_startup", "_set_at_startup",
          "_mem_init", "mem_sem", "__mem_malloc", "__mem_free", "alloc_total",
          "alloc_total_with_memcheck", "GetFreeMemForMalloc", "GetFreeMemForAllocateMemory",
          "_find_ml_card", "ML_CARD", "_load_fonts", "font_dynamic", "dyn_fonts",
          "start_registered_task", "ml_shutdown_requested", "first_task", "_ml_cbr_init",
          "startup_inventory", "menu_upside_down", "memset", "ml_assert_handler",
          "ml_tasks_running", "menu_redraw", "shoot_task_redraw", "_lv_vsync_signal",
          "get_seconds_clock", "ml_refresh_display_needed", "get_audio_levels", "gui_sem",
          "gui_open_menu", "lens_focus_start", "lens_focus_stop", "NotifyBox",
          "eos5ds_screen", "eos5ds_frame", "eos5ds_frame_valid", "bmp_lock",
          "bmp_vram", "bmp_vram_real", "bmp_vram_idle", "BMP_VRAM_START", "bmp_idle_copy",
          "bmp_fill", "rgba_buffer_clear", "clrscr", "refresh_yuv_from_rgb",
          "bmp_putpixel_fast", "bmp_putpixel",
          "font_canon", "font_small", "font_med", "font_med_large", "font_large",
          "gui_menu_shown", "gui_stop_menu", "handle_ml_menu_keys", "handle_ml_menu_erase",
          "beta_warn", "menu_redraw_blocked", "eos5ds_menu_pending",
          "get_alo", "get_mlu", "get_htp", "gui_state", "lv", "lv_dispsize",
          "lv_disp_mode", "lv_movie_select", "shooting_type", "shooting_mode",
          "shooting_mode_custom", "_ext_monitor_rca", "rca_monitor", "hdmi_code",
          "ext_monitor_hdmi", "video_mode_fps_x100", "_prop_handlers_start",
          "_prop_handlers_end",
          "__wrap_create_named_semaphore", "__wrap_msg_queue_create",
          "_config_vars_start", "_config_vars_end", "config_autosave", "config_save",
          "config_save_at_shutdown", "FIO_CreateFile", "FIO_CreateDirectory",
          "FIO_WriteFile", "FIO_RemoveFile", "FIO_OpenFile", "FIO_CreateFileOrAppend",
          "menu_init", "debug_init", "debug_init_stuff", "config_load", "_hold_your_horses",
          "_tasks_start", "_tasks_end", "_init_funcs_start", "_init_funcs_end")


def check_core(c, flat, end):
    v.require(STUBS.items() <= c.items() and SYMBOLS.items() <= c.items() and
              all(c[k] == a | 1 for k, (a, _) in SERVICES.items()), "linked services")
    forbidden = ENGINE_WRITERS | {"module_load", "module_load_task", "tcc_new",
                                  "task_create_module_init", "task_create_module_load_task",
                                  "bootflag_write_bootblock", "sd_device", "cf_device",
                                  "fsuDecodePartitionTable", "_prop_request_change"}
    v.require(forbidden.isdisjoint(c), "unsupported application services")
    v.require({"RequestRPC", "RegisterRPCHandler"}.isdisjoint(c) and
              not any(k.startswith("ml_rpc_") for k in c), "unverified DIGIC RPC")
    v.require((CORE + len(flat) + 63) & ~63 == c["_bss_start"] <= c["_reloc"] and
              c["_reloc"] + 0x1e0 == c["ml_reserved_mem"] < end and
              (end + 63) & ~63 == c["_bss_end"] <= USER_END - 0x80010,
              "application RAM bounds")
    v.require(c["_ptp_handlers_start"] == c["_ptp_handlers_end"], "PTP enabled")

    def records(name, count, fmt):
        start, stop = c[f"_{name}_start"], c[f"_{name}_end"]
        v.require(CORE <= start < stop <= CORE + len(flat) and
                  stop - start == count * struct.calcsize(fmt), name + " bounds")
        return struct.iter_unpack(fmt, flat[start - CORE:stop - CORE])

    def code(address):
        return CORE <= address < c["_text_end"] and address % 4 == 0

    v.require(next(records("task_overrides", 1, "<II")) ==
              (c["gui_main_task"], c["ml_gui_main_task"]), "GUI override")
    stacks = 0
    for section, count in (("tasks", 15), ("init_funcs", 21)):
        for name, entry, priority, stack, arg in records(section, count, "<5I"):
            v.require(CORE <= name < CORE + len(flat) and
                      0 < flat[name - CORE:name - CORE + 128].find(b"\0") and code(entry),
                      section + " descriptor")
            if section == "tasks":
                v.require(0 < stack <= 0x8000 and not stack % 8, "task stack")
                stacks += stack
            else:
                v.require((priority, stack, arg) == (0, 0, 0), "init callback fields")
    for _, _, handler in records("prop_handlers", 127, "<III"):
        v.require(handler == 0 or code(handler), "property callback")
    print(f"RAM reserved {c['_bss_end'] - CORE}, remaining {USER_END - c['_bss_end']}, "
          f"registered stacks {stacks} bytes")


def check_package(s, raw, end, image, payload):
    v.require(len(image) == len(raw) == end - v.LOADER and not len(image) % 4 and
              s["autoexec_bin_footer"] == end - 8 and
              raw[-8:] == struct.pack("<II", 0xe12fff13, 0xcccccccc), "loader footer")
    v.require(raw[:-4] == image[:-4], "loader versus ELF")
    v.require(reduce(operator.xor, (w for w, in struct.iter_unpack("<I", image))) == 0,
              "loader XOR")
    start = s["cstart"] - v.LOADER
    guard = s["eos5ds_identity_check"] - v.LOADER
    v.require(s["_start"] == v.LOADER and 0 < guard and
              guard + 84 == s["blob_start"] - v.LOADER and
              struct.unpack_from("<4I", image, guard + 48) ==
              (0xfe141674, 0x80000382, 0xfe0eeb74, 0x2e312e31), "5DS product/version guard")
    v.require(v.LOADER < s["blob_start"] < s["blob_end"] == s["cstart"] and
              image[s["blob_start"] - v.LOADER:start] == payload, "embedded application")
    v.require(struct.unpack_from("<III", image, start + 0x228) ==
              (v.FW, v.FW + 0x40000, 0x3cd7c83b), "signature literals")
    v.check_transfer(image, start + 0x204)


def check_file_imports(objects):
    # Inspect the linked inputs. stubs.o also defines unused firmware names.
    v.require(objects and any(Path(o).name == "fio-ml.o" for o in objects), "missing FileIO inputs")
    names = {line.split()[-1] for line in v.tool("nm", "-u", *objects).splitlines()
             if line.split() and line.split()[0] == "U"}
    writers = {"_FIO_CreateFile", "_FIO_WriteFile", "_FIO_RemoveFile",
               "_FIO_CreateDirectory", "_FIO_RenameFile"}
    v.require(writers.isdisjoint(names), "FileIO writer import")
    v.require({"XimrExe", "bmp_vram_info"}.isdisjoint(names), "Canon display output import")


def audit(build, rom_path):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
              "5DS.114 ROM and signature")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        c, flat, end = v.check_elf(build / "magiclantern", CORE, tmp / "core", arm_exidx=True)
        v.require(flat == (build / "magiclantern.bin").read_bytes(), "core versus ELF")
        check_core(c, flat, end)
        outer = v.check_elf(build / "autoexec", v.LOADER, tmp / "loader")
        image = (build / "autoexec.bin").read_bytes()
        check_package(*outer, image, flat)
    # Permit split-host replay where the ARM tools and Unicorn live apart.
    record = {"sha256": sha256(flat).hexdigest(), "symbols": {k: c[k] for k in REPLAY}}
    record["loader"] = {k: outer[0][k] for k in
                        ("_start", "eos5ds_identity_check", "cstart", "sync_caches")}
    record["loader"]["sha256"] = sha256(image).hexdigest()
    (build / "application.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"PASS: {len(flat)}-byte core, {len(image)}-byte package, no undefined symbols")
    print("Package SHA-256", sha256(image).hexdigest())


if __name__ == "__main__":
    check_file_imports(sys.argv[3:])
    audit(Path(sys.argv[1]), Path(sys.argv[2]))
