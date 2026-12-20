"""Check the ordinary 5DS.114 package before any ML code is copied to RAM."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_PROT_EXEC, UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_PC
from test_application import inputs, v

CAM = Path(__file__).resolve().parents[1]
BASE = 0xfe000000
PRODUCT = 0xfe141674
VERSION = 0xfe0eeb74


def literal(rom, pc, reg):
    """Resolve the actual Thumb LDR literal, including PC alignment."""
    op, = struct.unpack_from("<H", rom, pc)
    v.require(op >> 8 == 0x48 + reg, f"literal at {pc:#x}")
    return ((pc + 4) & ~3) + 4 * (op & 255)


def check_constants(rom):
    v.require(literal(rom, 0x1415d6, 0) == PRODUCT - BASE and
              v.word(rom, PRODUCT - BASE) == 0x80000382, "5DS product")
    v.require(v.word(rom, literal(rom, 0xf048e, 2)) == VERSION and
              rom.startswith(b"1.1.4\0", VERSION - BASE), "5DS version")
    h = (CAM / "consts.h").read_text()
    macros = dict(re.findall(r"^#define\s+(\w+)[ \t]+(.+)$", h, re.M))
    # Address evidence and access width. Each offset is from the stock
    # Thumb base load, independent of the header being checked.
    for name, pc, reg, offset, width in (
        ("DISPLAY_IS_ON", 0x4618a0, 4, 1, 8),
        ("HALFSHUTTER_PRESSED", 0x20092a, 4, 0x14, 32),
        ("CONTROL_BV", 0x26486c, 1, 0x20, 16),
        ("CURRENT_GUI_MODE", 0x480052, 0, 0x58, 32),
    ):
        address = v.word(rom, literal(rom, pc, reg)) + offset
        v.require(f"uint{width}_t *){address:#x}" in macros[name], name)
    v.require(v.word(rom, literal(rom, 0x52fe00, 1)) == 0xa4bc and
              "*)0xa4bc" in h and "display[0x78 / 4] : display[0x70 / 4]" in h,
              "default display selection")
    # Reference or policy values are drift checks, not runtime observations.
    for name, expected in {
        "MIN_MSLEEP": 11, "NUM_PICSTYLES": 11, "FASTEST_SHUTTER_SPEED_RAW": 160,
        "MAX_AE_EV": 5, "FLASH_MIN_EV": -3, "FLASH_MAX_EV": 3, "CANON_SHUTTER_RATING": 150000,
        "AUDIO_MONITORING_HEADPHONES_CONNECTED": 0, "GUIMODE_PLAY": 1,
        "GUIMODE_MENU": 2, "GUIMODE_FOCUS_MODE": 10, "FIRMWARE_ENTRY_LEN": 0x140,
        "CSTART_LEN": 0xa0, "CARD_LED_ADDRESS": 0xd20b089c, "LEDON": 0xd0002, "LEDOFF": 0xc0003,
    }.items():
        v.require(int(macros[name].split()[0].strip("()"), 0) == expected, name)
    matrix = (CAM.parents[1] / "modules/raw_video/mlv_rec/dng/camera_id.h").read_text()
    row = matrix.split("0x80000382,", 1)[1].splitlines()[3]
    values = re.findall(r"-?\d+", h.split("#define CAM_COLORMATRIX1", 1)[1].split("\n\n")[0])
    v.require(len(values) == 18 and values == re.findall(r"-?\d+", row), "5DS daylight matrix")
    # Button numbers are static candidates. Pin the entire list so edits,
    # including newly enabled inputs, require a separate evidence review.
    keys = dict(re.findall(r"^#define ((?:BGMT|GMT)_\w+)\s+(0x\w+)",
                           (CAM / "gui.h").read_text(), re.M))
    buttons = "WHEEL_UP WHEEL_DOWN WHEEL_LEFT WHEEL_RIGHT PRESS_SET UNPRESS_SET MENU INFO "
    buttons += "PLAY TRASH PRESS_ZOOM_IN Q LV UNPRESS_UDLR PRESS_UP PRESS_RIGHT "
    buttons += "PRESS_LEFT PRESS_DOWN PRESS_HALFSHUTTER"
    names = ["BGMT_" + key for key in buttons.split()]
    names += ["GMT_GUICMD_PRESS_BUTTON_SOMETHING", "GMT_OLC_INFO_CHANGED"]
    codes = bytes.fromhex("00 01 02 03 04 05 06 07 0b 0d 12 1d 1e 37 38 3b 3c 3f 50 54 6a")
    v.require({k: int(n, 16) for k, n in keys.items()} == dict(zip(names, codes)), "GUI IDs")


def check_loader(image, target, rom, thumb, mutation=None):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    entry = target["_start"]
    cpu.mem_map(entry, (len(image) + 4095) & ~4095, UC_PROT_READ | UC_PROT_EXEC)
    cpu.mem_write(entry, image)
    # No device registers or destination RAM are mapped. Stop at the
    # firmware entry on rejection, or cstart on a match.
    for addr in (PRODUCT, VERSION, v.FW):
        page = addr & ~4095
        cpu.mem_map(page, 4096, UC_PROT_READ | UC_PROT_EXEC)
        cpu.mem_write(page, rom[page - BASE:page - BASE + 4096])
    if mutation:
        cpu.mem_write(*mutation)
    end = v.FW if mutation else target["cstart"]
    cpu.emu_start(entry | int(thumb), end, count=200000)
    v.require(cpu.reg_read(UC_ARM_REG_PC) == end, "loader disposition")


def run(build, rom):
    record = json.loads((build / "application.json").read_text())["loader"]
    image = (build / "autoexec.bin").read_bytes()
    v.require(sha256(image).hexdigest() == record["sha256"], "wrong audited loader")
    check_constants(rom)
    trials = [None, (PRODUCT, struct.pack("<I", 0x80000401)), (PRODUCT, bytes(4)),
              (VERSION, b"1.1.1\0"), (VERSION, b"1.0.4\0"), (VERSION + 5, b"X")]
    for thumb in (False, True):
        for mutation in trials:
            check_loader(image, record, rom, thumb, mutation)
    print("PASS: 5DS constants, ARM and Thumb loader entry, two matches and ten rejections")


if __name__ == "__main__":
    run(Path(sys.argv[1]), inputs()[0])
