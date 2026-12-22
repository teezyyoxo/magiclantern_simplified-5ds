"""Verify the staged V10 application, its package and its split-host symbol record."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

from check_application import REPLAY, check_core, check_package
from verify import CORE, v

TAG = "v10"
PACKAGE = "5DS-114-v10-static-menu.BIN"
OUTPUTS = {
    "magiclantern.bin": "v10.bin", "magiclantern": "v10.elf", "location.map": "v10.map",
    "autoexec.bin": PACKAGE, "autoexec": "loader.elf", "autoexec.map": "loader.map",
}

ASSET_HASH = "a40b61d0b1ae625275d70e1eeff949d9af3934b29481e891e6b3c1b31345b4c1"
PINS = {
    "v10.bin": "c4a699dee4ebd1069886d88c3e19bdcde30a28e8848371a84f32693c9cd6924b",
    PACKAGE: "ace4ed60007e44aa08b68be773644ce6b45d778dc255ef4cd9437b3e479d846b",
}
EXTRA = ("boot_pre_init_task", "v10_post_init", "boot_post_init_task", "v10_event",
         "panel", "attempted", "shoot", "paint", "_text_end")
RECORD = "replay.json"
RECORD_HASH = "6091f2f6ba0103e122b07dbf145df1e0a28a003a5f93fdd7862d09e291402987"


def inputs(out, rom_path, profile=sys.modules[__name__]):
    rom = rom_path.read_bytes()
    v.require(sha256(rom).hexdigest() == v.ROM_HASH and
              sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
              "5DS.114 ROM1 identity")
    v.require(struct.unpack_from("<III", rom, 0xee388) == (CORE, 0x1149f4, 0x2e0df4)
              and rom[0xee322:0xee326] == bytes.fromhex("4ff43a10"), "stock cstart bounds")
    files = {}
    for name, digest in profile.PINS.items():
        data = (out / name).read_bytes()
        v.require(sha256(data).hexdigest() == digest, name + " digest")
        files[name] = data
    return rom, files[profile.TAG + ".bin"], files[profile.PACKAGE]


def manifest(out, profile=sys.modules[__name__]):
    names = sorted([*profile.OUTPUTS.values(), RECORD])
    return "".join(f"{sha256((out / n).read_bytes()).hexdigest()}  {n}\n" for n in names)


def verify(out, rom_path, *, building=False, profile=sys.modules[__name__]):
    label = profile.TAG.upper()
    rom, core, image = inputs(out, rom_path, profile)
    v.require(f"Magic Lantern {label} | EOS 5DS 1.1.4 | static Shoot".encode() in image and
              f"{profile.TAG}.5DS.114".encode() in core, label + " labels")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        elf = out / (profile.TAG + ".elf")
        s, flat, end = v.check_elf(elf, CORE, tmp / "inner", arm_exidx=True)
        v.require(flat == core, "application versus ELF")
        check_core(s, flat, end)
        outer = v.check_elf(out / "loader.elf", v.LOADER, tmp / "outer")
        check_package(*outer, image, core)
        # Inspect the actual literals reached by the two BLX instructions.
        p = s["my_init_task"] - CORE
        v.require(v.word(core, p + 0x2c) == 0xe12fff33 and
                  v.word(core, p + 0x88) == 0xe12fff34 and
                  v.word(core, p + 0x94) == 0xe12fff33 and
                  v.word(core, p + 0xac) == s["boot_pre_init_task"] and
                  v.word(core, p + 0xb8) == 0xfe0ee525 and
                  v.word(core, p + 0xbc) == s["v10_post_init"] and
                  s["v10_post_init"] != s["boot_post_init_task"] and
                  s["_bss_start"] <= s["panel"] <= s["_bss_end"] - 72 and
                  s["_bss_start"] <= s["attempted"] < s["_bss_end"],
                  label + " entry or state bounds")
        if "underlay" in profile.EXTRA:
            v.require(s["_bss_start"] <= s["underlay"] <= s["_bss_end"] - 19392 and
                      CORE <= s["stage_window"] < s["_text_end"], "passive menu layout")
        start = s["shoot"] - CORE
        v.require(sha256(core[start:start + 10070]).hexdigest() == ASSET_HASH,
                  "embedded static menu")
        record = {"sha256": sha256(core).hexdigest(), "symbols": {k: s[k] for k in REPLAY + profile.EXTRA}}
        record["loader"] = {k: outer[0][k] for k in
                            ("_start", "eos5ds_identity_check", "cstart", "sync_caches")}
        record["loader"]["sha256"] = sha256(image).hexdigest()
        data = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
        v.require(sha256(data).hexdigest() == profile.RECORD_HASH, label + " symbol record digest")
        if building:
            (out / RECORD).write_bytes(data)
        else:
            v.require((out / RECORD).read_bytes() == data, "replay versus ELF")
            v.require((out / "SHA256SUMS").read_bytes() == manifest(out, profile).encode(), "manifest")
        v.check_fixups(rom, s, elf, tmp)
    print(f"PASS: {label} staged entry, ordinary ML registry, loader and relocation")
    print(profile.PACKAGE, len(image), sha256(image).hexdigest())


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
