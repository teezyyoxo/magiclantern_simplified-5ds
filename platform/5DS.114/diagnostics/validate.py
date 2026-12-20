"""Offline checks for the 5DS.114 V6 and V7 diagnostics. Uses only local files."""
import argparse
from functools import reduce
from hashlib import sha256
import operator
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent
TOOLS = Path(os.getenv("ARM_BINPATH", "/Applications/ArmGNUToolchain/13.3.rel1/arm-none-eabi/bin"))
HEADLESS = os.getenv("GHIDRA_HEADLESS", "/opt/homebrew/opt/ghidra/libexec/support/analyzeHeadless")
LOADER = 0x00800000
CORE = 0x001CC400
FW = 0xFE0A0000
CSTART = 0xFE0EE2FC
PAYLOAD_HASH = "03edca6777b6aadb60a2c49e0bceed0ee180856b77666491a34a170628b12755"
V7_PAYLOAD_HASH = "5fd1f79ec7b91665d50fa961d51ad3118079799bb49f184c090ec2c327fab7c2"
V7B_PAYLOAD_HASH = "03242c84183c52ec9af2d7761033263d6c9af56a97458a1b7320bc6c7cc215f8"
V7C_PAYLOAD_HASH = "d850829f6bc3c31f1f9004c677ddf2c207f928a816a60a5ad0034c58b560b5ee"
V7D_PAYLOAD_HASH = "c44b3a921bb3274ce8ef061e30c8542aaddec4664505d360c2fbc47d1cb2b453"
V7E_PAYLOAD_HASH = "1469e926858baa073d1f933ccd3a1acf366868198d5318493a70b658b7832e03"
V7F_PAYLOAD_HASH = "e7cb4d5e56207a4253cd5faf596f1a59d9e1b3a75925cf615f8b163854ba3fca"
V7G_PAYLOAD_HASH = "cd62c5b4bba670eb123ebcf7ea2f6d983440ccbb6478c8c0e2f4f2e7014c11bd"
V7K_PAYLOAD_HASH = "c6905b13179e966bd91f91eb7eab80524ca93f45e9cd9bf885cb9696190fb50f"
V7J_PAYLOAD_HASH = "71c36116b1fc681a06bf76fbd705b6e6051ac1db8a84c42bad6be2d22734990c"
V7I_PAYLOAD_HASH = "37334d95f654f60d269463e8b114ffa00eb0159151c2df8b576177e3a9280061"
V7H_PAYLOAD_HASH = "22b87af227083d50c32fe08724165e6a3af93ec36366a1e87c21208f0bd7c958"
V7 = "v7a-entry"
V7B = "v7b-restart"
V7C = "v7c-bss-end"
V7D = "v7d-romcopy"
V7E = "v7e-patches"
V7F = "v7f-syncend"
V7G = "v7g-startup"
V7H = "v7h-creator"
V7I = "v7i-taskrun"
V7J = "v7j-preinit"
V7K = "v7k-postinit"
INNER_MARKERS = {V7: "prism_inner_entry", V7B: "prism_restart_entry",
                 V7C: "prism_bss_cleared", V7D: "prism_rom_copied",
                 V7E: "prism_branches_patched", V7F: "prism_cache_returned",
                 V7G: "prism_relocated_startup", V7H: "prism_create_entry",
                 V7I: "prism_init_entry", V7J: "prism_pre_init", V7K: "prism_post_init"}
MARKERS = {"v6a-xor": "prism_xor_passed", "v6b-signature": "prism_signature_passed",
           "v6c-handoff": "prism_before_handoff"}
REVIEW_HASHES = {
    V7K: "c5e14de3da10950815aa1e34dc5fd4d1296fa6854176380673ca55442a152aaa",
    V7J: "e50590ed32048798002e20294cd3296b0c6e65007f174d7b8df8533e04208b95",
    V7I: "443e3432606f3a23eed5347de7d1283d2b71b7e1b2dcf38c356bd800d82e3dc4",
    V7H: "f39333e1064b3a235c918bced03b1d048d47d78625607e25bc4d4c738f60847f",
    V7G: "7f0a324416e420bb63887303845344dee05d5b08313578e80e3a6e2e3b9faf4d",
    V7F: "74dd0009a4a320fb82a9f7e890950c4b7c1ca9a5c457808fd2fe2ed70de32d49",
    V7E: "03c91ea54702522ae67c56e2d3e9f58e29d9733e45ee1ecffc841823ccfe6e76",
    V7D: "e83522e91d1731a104df5772c457d1bda8e06e26362704490132b1789f5059b4",
    V7C: "d77971446a1b073e50034843d9c74f321dc6e472fc7989c4da71f8f402806f6e",
    V7B: "da96cf316f48988b971dc5845fdca56690c0b6a44797f7b27024a220d7596bf7",
    V7: "a46dec190ef51d156889e2e0f1b39f32dd424698287fe6a049d9d97fcb572f73",
    "v6a-xor": "5623cb2403b83f01b7a950d124e503c47c56f2a2e0c985e2d977ab874ac53a2d",
    "v6b-signature": "3e2e11051d27346db1098cfb37971286b1fc825c64788b15ed784974e1a2d666",
    "v6c-handoff": "dc0eee5d2c63b465c20f166d3463ddbe7fa92ace9870ef52056c6e4ad7b90f3c",
}
ROM_HASH = "f20180100e7428449203937dc6867104f4d62a455bcf0738f01a3e6a0b911cdc"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def tool(name, *args):
    return subprocess.check_output([TOOLS / ("arm-none-eabi-" + name), *args], text=True)


def word(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def check_elf(path, base, flat_out, *, arm_exidx=False):
    data = path.read_bytes()
    require(data[:7] == b"\x7fELF\x01\x01\x01" and
            struct.unpack_from("<HH", data, 16) == (2, 40), f"{path.name}: expected ELF32 LE ARM EXEC")
    entry, phoff = struct.unpack_from("<II", data, 24)
    phsize, count = struct.unpack_from("<HH", data, 42)
    require(entry == base and (phsize, count) == (32, 2 if arm_exidx else 1),
            f"{path.name}: entry or program headers")
    if arm_exidx:
        exidx = struct.unpack_from("<8I", data, phoff)
        phoff += phsize
    kind, offset, vaddr, paddr, filesz, memsz, flags, align = struct.unpack_from("<8I", data, phoff)
    require(kind == 1 and vaddr == paddr == base and flags & 1 and
            0 < filesz <= memsz and offset + filesz <= len(data), f"{path.name}: load segment")
    attrs = tool("readelf", "-A", path)
    require("Tag_CPU_arch: v7" in attrs and "Tag_CPU_arch_profile: Realtime" in attrs and
            "Tag_ARM_ISA_use: Yes" in attrs, "expected ARMv7-R")
    require(not tool("nm", "-u", path).strip(), f"{path.name}: unresolved symbols")
    require("There are no relocations" in tool("readelf", "-rW", path), f"{path.name}: relocations")
    symbols = {}
    for line in tool("nm", "--defined-only", path).splitlines():
        address, _, name = line.split(maxsplit=2)
        symbols[name] = int(address, 16)
    require(symbols["_start"] == base, f"{path.name}: _start")
    if arm_exidx:
        # The linker defines __exidx_start before aligning the section.
        start, end = (symbols["__exidx_start"] + 3) & ~3, symbols["__exidx_end"]
        require(base <= start < end == base + filesz and (end - start) % 8 == 0 and
                exidx == (0x70000001, offset + start - base, start, start,
                          end - start, end - start, 4, 4), "ARM exception index")
    tool("objcopy", "-O", "binary", path, flat_out)
    flat = flat_out.read_bytes()
    require(flat == data[offset:offset + filesz], f"{path.name}: ELF vs flat load image")
    return symbols, flat, base + memsz


def decode_thumb(data, offset, pc):
    first, second = struct.unpack_from("<HH", data, offset)
    kind = second & 0xd000
    names = {0x9000: "b.w", 0xc000: "blx", 0xd000: "bl"}
    require(first & 0xf800 == 0xf000 and kind in names, f"unexpected branch at {pc:#x}")
    s = first >> 10 & 1
    i1 = 1 ^ s ^ (second >> 13 & 1)
    i2 = 1 ^ s ^ (second >> 11 & 1)
    delta = (s << 24 | i1 << 23 | i2 << 22 | (first & 1023) << 12 | (second & 2047) << 1)
    origin = pc + 4
    if kind == 0xc000:
        require(second & 1 == 0, "invalid Thumb BLX")
        origin &= ~3
    return names[kind], (origin + delta - (s << 25)) & 0xffffffff


def check_fixups(rom, symbols, elf, tmp, transfer=None):
    regions = rom[0xa0000:0xa0140] + rom[0xee2fc:0xee39c]
    source = tmp / "regions"
    result = tmp / "relocated"
    source.write_bytes(regions)
    base = symbols["_reloc"]
    env = dict(os.environ)
    # Keep the owner's Ghidra project, preferences and script cache separate.
    env["GHIDRA_HEADLESS_JAVA_OPTIONS"] = " ".join(
        f"-Dapplication.{key}dir={tmp / key}" for key in ("settings", "cache", "temp"))
    env["JAVA_TOOL_OPTIONS"] = (env.get("JAVA_TOOL_OPTIONS", "") + f' -Duser.home="{tmp}"').strip()
    probe = []
    if transfer is not None:
        found = [v for v, name in INNER_MARKERS.items() if name in symbols]
        require(len(found) == 1, "expected one inner probe")
        variant = found[0]
        marker = INNER_MARKERS[variant]
        end = symbols[marker + "_end"]
        probe = [hex(end), hex(symbols["copy_and_restart"]), tmp / "outer.raw", hex(transfer)]
        if variant != V7:
            probe.extend([hex(symbols["_bss_start"]), hex(symbols["_bss_end"])])
        if variant in (V7C, V7D, V7E, V7F, V7G, V7H, V7I, V7J, V7K):
            probe.append(hex(symbols[marker]))
        if variant in (V7D, V7E, V7F, V7G, V7H, V7I, V7J, V7K):
            probe.append(hex(symbols["patch_thumb_branch"]))
        if variant in (V7E, V7F, V7G, V7H, V7I, V7J, V7K):
            probe.append("post-patch")
        if variant in (V7F, V7G, V7H, V7I, V7J, V7K):
            probe.append("post-sync")
        if variant in (V7G, V7H, V7I, V7J, V7K):
            # Only the reviewed ROM overwrites both scratch inputs immediately.
            pre = rom[0xee2dc:0xee2fc]
            require(sha256(pre[:6]).hexdigest() ==
                    "a7fd9b647a706d8ed1e77c45897a85499e4381abda235ea883db91d542051daf",
                    "pre-cstart register overwrite")
            (tmp / "pre-cstart").write_bytes(pre)
            probe.append(hex(symbols["prism_reloc_handoff"]))
        if variant in (V7H, V7I, V7J, V7K):
            probe.extend(hex(symbols[n]) for n in ("my_pre_cstart_func", "my_bzero32", "my_init_task"))
        if variant in (V7I, V7J, V7K):
            probe.extend(hex(symbols[n]) for n in ("my_create_init_task", "boot_pre_init_task"))
        if variant == V7J:
            probe.append("pre-init")
        elif variant == V7K:
            probe.extend(["post-init", hex(symbols["boot_post_init_task"])])
    # Never reuse a previous successful emulator result when retesting a bundle.
    result.unlink(missing_ok=True)
    (tmp / "first-store").unlink(missing_ok=True)
    run = subprocess.run([HEADLESS, tmp, "prism", "-import", elf.resolve(), "-noanalysis",
                          "-deleteProject", "-scriptPath", Path(os.getenv("PRISM_TREE", KIT.parents[3] / "prism")) / "research/5ds/ghidra",
                          "-postScript", "PrismRelocCheck.java", source, result,
                          hex(symbols["sync_caches"]), hex(base), *probe],
                         capture_output=True, text=True, env=env, timeout=180)
    require(run.returncode == 0 and result.is_file(), "Ghidra fixup check failed\n" +
            run.stdout[-12000:] + run.stderr[-2000:])
    if len(probe) >= 6:
        # Written only after the emulator sees every BSS word clear in order.
        first = int((tmp / "first-store").read_text(), 16)
        # V7j and V7k live in boot_hooks.o after restart in the link map.
        lower = symbols["copy_and_restart"] if variant in (V7J, V7K) else end
        require(lower <= first < symbols["_bss_start"] and first % 4 == 0,
                "BSS store outside restart body")
        if variant in (V7C, V7D, V7E, V7F):
            # The store is out of line, at a higher PC than the marker.
            require(first == symbols["copy_and_restart"] + 0x180, "unexpected BSS store PC")
        if variant in (V7G, V7H, V7I, V7J, V7K):
            require(first == symbols["copy_and_restart"] + 0x90, "unexpected startup BSS store PC")
        print(f"First observed BSS clear at {first:#010x}")
    check_relocated(regions, result.read_bytes(), symbols)


def check_relocated(regions, fixed, symbols):
    base = symbols["_reloc"]
    reference = bytearray(regions)
    cases = [
        (0xa4, FW + 0xa4, "bl", 0xfe0ee2dc, "blx", symbols["my_pre_cstart_func"]),
        (0xfe, FW + 0xfe, "b.w", CSTART, "b.w", base + 0x140),
        (0x15e, CSTART + 0x1e, "blx", 0xfe3f4518, "blx", symbols["my_bzero32"]),
        (0x1b2, CSTART + 0x72, "blx", 0xfe3f3fc8, "blx", symbols["my_create_init_task"]),
    ]
    for off, pc, original_op, original_target, opcode, target in cases:
        require(decode_thumb(regions, off, pc) == (original_op, original_target),
                f"stock branch at {pc:#x}")
        require(decode_thumb(fixed, off, base + off) == (opcode, target),
                f"relocated {opcode} at {base + off:#x} should reach {target:#x}")
        reference[off:off+4] = fixed[off:off+4]
        print(f"{pc:#010x} {original_op} {original_target:#010x} -> "
              f"{base + off:#010x} {opcode} {target:#010x}")
    require(fixed == reference, "unexpected changes outside four relocated branch sites")


def marker_bytes(restart, *, post_bss=False, post_copy=False, post_patch=False, post_sync=False,
                 relocated=False):
    # Independently pin the ARM instructions, including MMIO, loop counts,
    # and the exact save/restore pair. Each variant checks its own branch.
    words = [0xe92d000f, 0xe10f0000, 0xe300189c, 0xe34d120b]
    off = (0xe3002003, 0xe340200c)
    on = (0xe3002002, 0xe340200d)
    store = (0xe5812000, 0xf57ff04f)
    short, long = 0xe3a02502, 0xe3a02506
    levels = [(off, 0xe3a02402)]
    pulses = (short, long, short) if restart else (long, long)
    if post_bss:
        pulses = (long, short, short)
    if post_copy:
        pulses = (short, short, long)
    if post_patch or post_sync:
        levels = [(off, 0xe3a02401)]
        pulses = (short, long, long) if post_sync else (long, short, long)
    if relocated:
        words[0] = 0xe1a03002  # Preserve R2 in R3 without touching Canon's new stack.
        levels = [(off, 0xe3a02401)]
        pulses = (long, long, short)
    for delay in pulses:
        levels.extend([(on, delay), (off, short)])
    for level, delay in levels:
        words.extend((*level, *store, delay, 0xe2522001, 0x1afffffd))
    words.extend((*on, *store, 0xe128f000, 0xe1a02003 if relocated else 0xe8bd000f))
    return struct.pack(f"<{len(words)}I", *words)


def check_inner(c, payload):
    marker = marker_bytes(False)
    end = CORE + len(marker)
    require(c["prism_inner_entry"] == c["_start"] == CORE and
            c["prism_inner_entry_end"] == end, "inner marker location")
    require(payload.startswith(marker),
            "inner state preservation or pulse sequence")
    delta = c["copy_and_restart"] - (end + 8)
    require(0 <= delta < (1 << 25) and delta % 4 == 0 and
            word(payload, end - CORE) == (0xea000000 | (delta >> 2)), "inner ARM continuation")


def check_restart(c, payload):
    marker = marker_bytes(True)
    dest = c["copy_and_restart"]
    end = dest + len(marker)
    require(c["_start"] == CORE and CORE < dest and end + 4 <= CORE + len(payload)
            and dest % 4 == 0 and c["prism_restart_entry"] == dest
            and c["prism_restart_entry_end"] == end, "restart marker location")
    require(not {"prism_inner_entry", "prism_inner_entry_end"}.intersection(c)
            and marker_bytes(False) not in payload, "unexpected V7a marker")
    delta = dest - (CORE + 8)
    require(-(1 << 25) <= delta < (1 << 25) and
            word(payload, 0) == (0xea000000 | ((delta >> 2) & 0xffffff)),
            "_start must B directly to ARM copy_and_restart")
    require(payload[dest-CORE:end-CORE] == marker and payload.count(marker) == 1,
            "restart state preservation or pulse sequence")
    # Basic asm falls directly into the compiler's BSS setup. Reject a
    # detour here. Ghidra checks the actual writes through the whole loop.
    first = word(payload, end - CORE)
    reg = (first >> 12) & 15
    if reg < 13 and first & 0xffff0000 == 0xe59f0000:  # ARM LDR Rd, [PC, #imm]
        literal = end - CORE + 8 + (first & 0xfff)
        require(literal % 4 == 0 and literal + 4 <= len(payload) and
                word(payload, literal) in (c["_bss_start"], c["_bss_end"]),
                "restart BSS literal")
    else:
        require(reg < 13 and first & 0xffff0fff == 0xe3a00000,  # ARM MOV Rd, #0
                "unexpected restart continuation")


def check_bss_cleared(c, payload):
    marker = marker_bytes(True, post_bss=True)
    dest, start, end = (c[key] for key in ("copy_and_restart", "prism_bss_cleared",
                                            "prism_bss_cleared_end"))
    require(c["_start"] == CORE and CORE + 8 <= dest and dest % 4 == 0 and
            start == dest + 20 and end == start + len(marker) and
            end + 0xa0 <= CORE + len(payload), "BSS marker location")
    require(not any(k.startswith(("prism_inner_entry", "prism_restart_entry")) for k in c)
            and marker_bytes(False) not in payload and marker_bytes(True) not in payload,
            "competing V7 marker")
    require(word(payload, 0) == 0xea000000 | ((dest - CORE - 8) >> 2),
            "direct ARM restart branch")
    # Pin GNU 13.3's complete inlined zero_bss loop. The lower-than branch
    # jumps forward to STR, which branches back to CMP until R3 reaches R2.
    require(struct.unpack_from("<5I", payload, dest - CORE) ==
            (0xe59f318c, 0xe3a01000, 0xe59f2188, 0xe1530002, 0x3a00005a) and
            struct.unpack_from("<2I", payload, end - CORE + 0x80) ==
            (0xe4831004, 0xeaffffa0) and
            struct.unpack_from("<2I", payload, end - CORE + 0x94) ==
            (c["_bss_start"], c["_bss_end"]), "BSS loop, branch or bounds")
    require(payload[start-CORE:end-CORE] == marker and payload.count(marker) == 1,
            "post-BSS register preservation or pulse sequence")
    require(word(payload, end - CORE) == 0xe59f4094 and
            word(payload, end - CORE + 0x9c) == c["_reloc"], "ROM copy continuation")


def check_rom_copied(c, payload):
    marker = marker_bytes(True, post_copy=True)
    dest = c["copy_and_restart"]
    start, end = c["prism_rom_copied"], c["prism_rom_copied_end"]
    require(c["_start"] == CORE and CORE + 8 <= dest and dest % 4 == 0 and
            start == dest + 0x4c and end == start + len(marker) and
            end + 0x7c <= CORE + len(payload), "ROM marker location")
    require(not any(k.startswith(tuple(n for v, n in INNER_MARKERS.items() if v != V7D))
                    for k in c) and
            all(p not in payload for p in (marker_bytes(False), marker_bytes(True),
                                           marker_bytes(True, post_bss=True))), "competing V7 marker")
    require(word(payload, 0) == (0xea000000 | ((dest - CORE - 8) >> 2)), "direct ARM restart branch")
    check_copy_loops(c, payload, dest, end + 0x48)
    require(payload[start-CORE:end-CORE] == marker and payload.count(marker) == 1,
            "post-copy register preservation or pulse sequence")
    delta = c["patch_thumb_branch"] - (end + 12 + 8)
    require(CORE <= c["patch_thumb_branch"] < dest and delta % 4 == 0 and
            struct.unpack_from("<4I", payload, end - CORE) ==
            (0xe59f0070, 0xe2841d05, 0xe3811001, 0xeb000000 | ((delta >> 2) & 0xffffff)),
            "first patch continuation")


def check_copy_loops(c, payload, dest, store):
    # Both copies must finish, including the out-of-line second store.
    # The second loop pre-increments its destination, hence the -4 literal.
    require(struct.unpack_from("<5I", payload, dest - CORE) ==
            (0xe59f318c, 0xe3a01000, 0xe59f2188, 0xe1530002, 0x3a00005a) and
            struct.unpack_from("<2I", payload, store - CORE) ==
            (0xe4831004, 0xeaffffa0), "BSS loop")
    require(struct.unpack_from("<14I", payload, dest - CORE + 20) ==
            (0xe59f4180, 0xe59f3180, 0xe1a02004, 0xe59f117c,
             0xe4930004, 0xe4820004, 0xe1530001, 0x1afffffb,
             0xe59f316c, 0xe59f216c, 0xe3c33001, 0xe28310a0, 0xe1530001, 0x1a00004e) and
            struct.unpack_from("<3I", payload, store - CORE + 8) ==
            (0xe4930004, 0xe5a20004, 0xeaffffab), "ROM copy loops")
    require(struct.unpack_from("<8I", payload, store - CORE + 20) ==
            (c["_bss_start"], c["_bss_end"], c["_reloc"], FW, FW + 0x140,
             CSTART | 1, c["_reloc"] + 0x13c, FW + 0xfe), "ROM copy or patch bounds")


def check_branches_patched(c, payload):
    check_patch_sequence(c, payload, V7E)


def check_cache_returned(c, payload):
    check_patch_sequence(c, payload, V7F)


def check_patch_sequence(c, payload, variant):
    # The two builds differ in the position of the probe relative to BLX R3.
    post_sync = variant == V7F
    name = INNER_MARKERS[variant]
    markers = inner_sequences()
    marker = markers[variant]
    dest = c["copy_and_restart"]
    start, end = c[name], c[name + "_end"]
    after_patches = dest + 0x80
    store = dest + 0x180
    require(c["_start"] == CORE and CORE + 8 <= dest and dest % 4 == 0 and
            start == after_patches + (8 if post_sync else 0) and end == start + len(marker) and
            store + 0x50 <= CORE + len(payload), "patch marker location")
    require(word(payload, 0) == (0xea000000 | ((dest - CORE - 8) >> 2)), "direct ARM restart branch")
    require(not any(k.startswith(tuple(n for v, n in INNER_MARKERS.items() if v != variant))
                    for k in c) and all(p not in payload for v, p in markers.items() if v != variant),
            "competing V7 marker")
    check_copy_loops(c, payload, dest, store)
    # ARM BL displacements are relative to the instruction address plus eight.
    patcher = c["patch_thumb_branch"]
    require(CORE <= patcher < dest and patcher % 4 == 0, "patcher boundary")
    def call(pc):
        return 0xeb000000 | (((patcher - pc - 8) >> 2) & 0xffffff)
    require(struct.unpack_from("<13I", payload, dest - CORE + 0x4c) == (
        0xe59f015c, 0xe2841d05, 0xe3811001, call(after_patches - 40),
        0xe59f1150, 0xe59f0150, call(after_patches - 28),
        0xe59f114c, 0xe59f014c, call(after_patches - 16),
        0xe59f1148, 0xe59f0148, call(after_patches - 4)), "four patch calls before marker")
    require(struct.unpack_from("<7I", payload, store - CORE + 0x34) == (
        c["my_pre_cstart_func"], FW + 0xa4, c["my_bzero32"], CSTART + 0x1e,
        c["my_create_init_task"], CSTART + 0x72, c["sync_caches"]), "patch and cache literals")
    require(payload[start-CORE:end-CORE] == marker and payload.count(marker) == 1,
            "register preservation or pulse sequence")
    if post_sync:
        require(struct.unpack_from("<2I", payload, after_patches - CORE) ==
                (0xe59f3144, 0xe12fff33), "cache synchronization must precede marker")
        require(struct.unpack_from("<3I", payload, end - CORE) ==
                (0xe284400d, 0xe12fff34, 0xeafffffe), "relocated Thumb transfer after marker")
        cache = c["sync_caches"] - CORE
        require(cache >= store + 0x50 - CORE and cache % 4 == 0 and cache + 0xb8 <= len(payload) and
                word(payload, cache) == 0xe92d41f0 and word(payload, cache + 0xb4) == 0xe8bd81f0,
                "cache save and return")
    else:
        require(struct.unpack_from("<5I", payload, end - CORE) ==
                (0xe59f3058, 0xe284400d, 0xe12fff33, 0xe12fff34, 0xeafffffe),
                "cache synchronization and relocated entry continuation")


def create_marker_bytes(variant=V7H):
    """R12 holds the lamp address. R3 handles literal loads and waits."""
    if variant == V7K:
        start, off, on = 0x1cc8cc, 0x1cca00, 0x1cca04
        pattern = (2, 3, 1, 1, 1, 1, 1, 1, 1)
    elif variant == V7J:
        start, off, on = 0x1cc89c, 0x1cca00, 0x1cca04
        pattern = (2, 1, 1, 3, 1, 1, 1, 1, 1)
    elif variant == V7I:
        start, off, on = 0x1cc62c, 0x1cc894, 0x1cc898
        pattern = (2, 1, 1, 1, 1, 3, 1, 1, 0)
    else:
        require(variant == V7H, "unexpected task probe")
        start, off, on = 0x1cc534, 0x1cc8ac, 0x1cc8b0
        pattern = (2, 1, 1, 1, 1, 1, 1, 3, 1, 0)
    delays = ({1: 0xe3a03502, 2: 0xe3a03401, 3: 0xe3a03506} if variant == V7H else
              {1: 0xe3a03501, 2: 0xe3a03502, 3: 0xe3a03503})
    words = [0xe300c89c, 0xe34dc20b]
    for i, ticks in enumerate(pattern):
        address = on if i % 2 else off
        delta = address - (start + 4 * len(words) + 8)
        words.extend((0xe59f3000 | delta, 0xe58c3000, 0xf57ff04f))
        if ticks:
            delay = delays[ticks]
            words.extend((delay, 0xe2533001, 0x1afffffd))
    return struct.pack(f"<{len(words)}I", *words)


def inner_sequences():
    return {V7: marker_bytes(False), V7B: marker_bytes(True), V7C: marker_bytes(True, post_bss=True),
            V7D: marker_bytes(True, post_copy=True), V7E: marker_bytes(True, post_patch=True),
            V7F: marker_bytes(True, post_sync=True), V7G: marker_bytes(True, relocated=True),
            V7H: create_marker_bytes(), V7I: create_marker_bytes(V7I), V7J: create_marker_bytes(V7J),
            V7K: create_marker_bytes(V7K)}


def check_relocated_startup(c, payload):
    check_startup_path(c, payload, V7G)


def check_create_entry(c, payload):
    check_startup_path(c, payload, V7H)
    end = c["prism_create_entry_end"] - CORE
    require(c["prism_create_entry"] == 0x1cc534 and c["copy_and_restart"] == 0x1cc7c4 and
            c["_reloc"] == 0x1cca40 and c["_bss_end"] == 0x1ccc40 and
            c["sync_caches"] == 0x1cc8d8, "V7h layout")
    require(struct.unpack_from("<2I", payload, 0x1cc8ac-CORE) == (0xc0003, 0xd0002),
            "V7h lamp literals")
    check_creator_body(c, payload, end, 0x1cc704)


def check_creator_body(c, payload, end, task):
    # R12, R3 and NZCV are dead at entry. Pin the two loads and CMP and the
    # complete V7g guard path through both fail loops, before its literal pool.
    require(struct.unpack_from("<3I", payload, end) == (0xe590c010, 0xe5903000, 0xe15c0003) and
            sha256(payload[end:end+0xa8]).hexdigest() ==
            "85ff1be57f3dc2ef45e8a73349a1b34a4f73c31a585208f22a07903ae6464c59",
            "creator descriptor guards")
    require(struct.unpack_from("<7I", payload, end+0xa8) ==
            (CORE, c["_bss_end"], c["_reloc"], 0x840, 0x8000f, c["my_init_task"], c["create_init_task"])
            and c["create_init_task"] == 0xfe3f3fc8 and c["my_init_task"] == task,
            "reservation or task destination")
    require(c["my_bzero32"] == CORE + end + 0xc4 and c["my_pre_cstart_func"] == c["my_bzero32"] + 12
            and struct.unpack_from("<3I", payload, end+0xc4) == (0xe59f3000, 0xe12fff13, 0xfe3f4518),
            "zeroing wrapper")


def check_init_entry(c, payload):
    check_startup_path(c, payload, V7I)
    require(c["my_create_init_task"] == 0x1cc534 and c["copy_and_restart"] == 0x1cc7ac and
            c["_reloc"] == 0x1cca40 and c["_bss_end"] == 0x1ccc40 and
            c["sync_caches"] == 0x1cc8b8 and c["boot_pre_init_task"] == 0x1cc970 and
            c["boot_post_init_task"] == 0x1cc99c and c["init_task"] == 0xfe0ee525,
            "V7i layout or task state")
    check_creator_body(c, payload, c["my_create_init_task"] - CORE, 0x1cc618)
    require(struct.unpack_from("<2I", payload, 0x1cc894-CORE) == (0xc0003, 0xd0002),
            "V7i lamp literals")
    # The compiler must preserve all four incoming arguments before R3 is reused.
    require(struct.unpack_from("<5I", payload, c["my_init_task"]-CORE) ==
            (0xe92d41f0, 0xe1a04000, 0xe1a05001, 0xe1a06002, 0xe1a07003),
            "V7i task prologue")
    require(struct.unpack_from("<2I", payload, c["prism_init_entry_end"]-CORE) ==
            (0xe59f2084, 0xe59f3084), "V7i usage loads")
    check_task_tail(c, payload, c["prism_init_entry_end"] + 8)
    check_plain_pre_hook(c, payload)


def check_plain_pre_hook(c, payload):
    require(struct.unpack_from("<11I", payload, c["boot_pre_init_task"]-CORE) ==
            (0xe59f3014, 0xe59f2014, 0xe5832000, 0xe59f3010, 0xe59f2010, 0xe583289c, 0xe12fff1e,
             c["prism_boot_stage"], 0x50524901, 0xd20b0000, 0xc0003), "plain pre-hook")


def check_hook_task(c, payload, post):
    require(c["my_create_init_task"] == 0x1cc534 and c["copy_and_restart"] == 0x1cc6d8 and
            c["_reloc"] == 0x1cca40 and c["_bss_end"] == 0x1ccc40 and
            c["sync_caches"] == 0x1cc7d8 and c["boot_pre_init_task"] == 0x1cc890 and
            c["boot_post_init_task"] == post and c["init_task"] == 0xfe0ee525,
            "hook layout or task state")
    check_creator_body(c, payload, c["my_create_init_task"] - CORE, 0x1cc618)
    # Without V7i the compiler interleaves the saves and two usage loads.
    require(struct.unpack_from("<7I", payload, c["my_init_task"]-CORE) ==
            (0xe92d41f0, 0xe1a06002, 0xe1a07003, 0xe59f208c, 0xe1a04000, 0xe59f3088, 0xe1a05001),
            "hook test task prologue")
    check_task_tail(c, payload, c["my_init_task"] + 28)


def check_pre_init(c, payload):
    check_startup_path(c, payload, V7J)
    check_hook_task(c, payload, 0x1cc99c)
    require(struct.unpack_from("<3I", payload, c["boot_pre_init_task"]-CORE) ==
            (0xe59f30f4, 0xe59f20f4, 0xe5832000), "V7j stage store before marker")
    require(struct.unpack_from("<8I", payload, c["prism_pre_init_end"]-CORE) ==
            (0xe59f3010, 0xe59f2010, 0xe583289c, 0xe12fff1e,
             c["prism_boot_stage"], 0x50524901, 0xd20b0000, 0xc0003), "V7j pre-hook tail")
    require(struct.unpack_from("<2I", payload, 0x1cca00-CORE) == (0xc0003, 0xd0002),
            "V7j lamp literals")


def check_post_init(c, payload):
    check_startup_path(c, payload, V7K)
    check_hook_task(c, payload, 0x1cc8bc)
    check_plain_pre_hook(c, payload)
    # This prologue saves the stock result in the stack frame via R4.
    require(struct.unpack_from("<4I", payload, c["boot_post_init_task"]-CORE) ==
            (0xe92d41f0, 0xe59f3120, 0xe59f5120, 0xe5853000), "V7k post-init stage store")
    # Keep the three original flashes, both BLs to the same sleep veneer,
    # the final stage store, stack restore, both literal pools and the veneer.
    tail = (
        0xe59f603c, 0xe3a04003, 0xe59f7038, 0xe586789c, 0xe3a000fa, 0xeb000010,
        0xe59f302c, 0xe586389c, 0xe3a000fa, 0xeb00000c, 0xe2544001, 0x1afffff6,
        0xe59f3018, 0xe5853000, 0xe8bd81f0, 0x50524902, c["prism_boot_stage"],
        0xd20b0000, 0xd0002, 0xc0003, 0x50524903, 0xc0003, 0xd0002, 0xe51ff004, 0xfe3f4500)
    require(c["msleep"] == 0xfe3f4500 and
            struct.unpack_from("<25I", payload, c["prism_post_init_end"]-CORE) == tail,
            "V7k sleep loop, stage or return")


def check_task_tail(c, payload, start):
    # Used memory, pre-hook, reserve check and fail loop, argument restore,
    # stock Thumb call, post-hook, epilogue and literal pool.
    body = (
        0xe59f8084, 0xe0433002, 0xe58831e4, 0xe59f307c, 0xe12fff33,
        0xe59821e4, 0xe59831e0, 0xe1520003, 0x9a00000c,
        0xe59f4068, 0xe3a02f7d, 0xe3a00003, 0xe1a01002, 0xe12fff34, 0xe3a02f7d, 0xe3a01064,
        0xe3a00003, 0xe12fff34, 0xe59f3048, 0xe3a00ffa, 0xe12fff33, 0xeafffff3,
        0xe1a03007, 0xe1a02006, 0xe1a01005, 0xe1a00004, 0xe59f402c, 0xe12fff34,
        0xe59f3028, 0xe1a04000, 0xe12fff33, 0xe1a00004, 0xe8bd81f0,
        CORE, c["_bss_end"], c["_reloc"], c["boot_pre_init_task"], c["info_led_blink"],
        c["msleep"], c["init_task"], c["boot_post_init_task"])
    require(struct.unpack_from("<41I", payload, start-CORE) == body,
            "task continuation")


def check_startup_path(c, payload, variant):
    """Pin the linked GNU 13.3 ARM wrapper, relocation loops, edits and handoff."""
    name = INNER_MARKERS[variant]
    start, end = c[name], c[name + "_end"]
    pre = c["my_pre_cstart_func"]
    wrapper = {V7G: pre, V7H: c["my_create_init_task"], V7I: c["my_init_task"] + 20,
               V7J: c["boot_pre_init_task"] + 12, V7K: c["boot_post_init_task"] + 16}[variant]
    dest, base, cache = c["copy_and_restart"], c["_reloc"], c["sync_caches"]
    marker = inner_sequences()[variant]
    if variant == V7K:
        position_ok = (cache + 0xb8 == c["boot_pre_init_task"] == start - 60 and
                       end + 100 <= CORE + len(payload))
    elif variant == V7J:
        position_ok = cache + 0xb8 == start - 12 and end + 32 == c["boot_post_init_task"]
    else:
        position_ok = end + 12 <= dest
    require(c["_start"] == CORE and CORE < start == wrapper and position_ok and
            end == start + len(marker) and dest + 0xe8 <= cache and
            cache + 0xb8 <= CORE + len(payload) and (start | dest | cache) % 4 == 0 and
            c["prism_reloc_handoff"] == dest + 0x84, "relocated wrapper or transfer location")
    require(word(payload, 0) == 0xea000000 | ((dest - CORE - 8) >> 2), "direct ARM restart branch")
    require(not any(k.startswith(tuple(n for v, n in INNER_MARKERS.items() if v != variant)) for k in c)
            and all(p not in payload for v, p in inner_sequences().items() if v != variant),
            "competing V7 marker")
    require(payload[start-CORE:end-CORE] == marker and payload.count(marker) == 1,
            "stackless startup marker or delay")
    tail = end if variant == V7G else pre
    require(CORE < tail <= dest - 12 and c["pre_cstart_func"] == 0xfe0ee2dd and
            struct.unpack_from("<3I", payload, tail-CORE) ==
            (0xe59f3000, 0xe12fff13, c["pre_cstart_func"]), "pre-cstart Thumb tail call")
    patcher = c["patch_thumb_branch"]
    require(CORE < patcher < start and patcher % 4 == 0, "patcher boundary")
    def call(offset):
        return 0xeb000000 | (((patcher - dest - offset - 8) >> 2) & 0xffffff)
    # The uninstrumented restart body now uses R3 for both indirect calls.
    body = (
        0xe59f309c, 0xe3a01000, 0xe59f2098, 0xe1530002, 0x3a00001e,
        0xe59f2090, 0xe59f3090, 0xe59f1090, 0xe4930004, 0xe4820004, 0xe1530001, 0x1afffffb,
        0xe59f3080, 0xe59f2080, 0xe3c33001, 0xe28310a0, 0xe1530001, 0x1a000013,
        0xe59f1070, 0xe59f0070, 0xe3811001, call(0x54),
        0xe59f1068, 0xe59f0068, call(0x60), 0xe59f1064, 0xe59f0064, call(0x6c),
        0xe59f1060, 0xe59f0060, call(0x78),
        0xe59f305c, 0xe12fff33, 0xe59f3058, 0xe12fff33, 0xeafffffe,
        0xe4831004, 0xeaffffdc, 0xe4930004, 0xe5a20004, 0xeaffffe6,
        c["_bss_start"], c["_bss_end"], base, FW, FW + 0x140, CSTART | 1,
        base + 0x13c, base + 0x140, FW + 0xfe, pre, FW + 0xa4,
        c["my_bzero32"], CSTART + 0x1e, c["my_create_init_task"], CSTART + 0x72,
        cache, base + 13)
    require(struct.unpack_from("<58I", payload, dest-CORE) == body, "startup restart or transfer")
    require(word(payload, cache-CORE) == 0xe92d41f0 and word(payload, cache-CORE+0xb4) == 0xe8bd81f0,
            "cache save and return")


def check_manifest(out, payload, image, variant=V7B):
    # A local integrity receipt, independent of the historical reviewed pins.
    series = variant.split("-")[0]
    entries = {f"prism-{series}-core.bin": payload, f"prism-{variant}.bin": image}
    expected = "".join(f"{sha256(entries[k]).hexdigest()}  {k}\n" for k in sorted(entries))
    require((out / "SHA256SUMS").read_text() == expected, f"{series} manifest mismatch")


def check_layout(c, payload_size, memory_end, restart, relocated=False):
    start, end, reloc = c["_bss_start"], c["_bss_end"], c["_reloc"]
    require(CORE + payload_size == start and start % 64 == end % 64 == 0 and
            start <= reloc and reloc % 4 == 0 and
            reloc + 0x1e0 <= memory_end <= end < LOADER, "relocation/BSS boundaries")
    if relocated:
        require(start == reloc and c["ml_reserved_mem"] == start + 0x1e0 and
                c["ml_used_mem"] == start + 0x1e4 and c["prism_boot_stage"] == start + 0x1e8 and
                memory_end == start + 0x1ec and end == start + 0x200, "startup BSS layout")
    elif restart:
        # GNU 13.3 puts the reservation word before the two ROM copies in V7b.
        require(c["ml_reserved_mem"] == start and reloc == start + 4 and
                c["ml_used_mem"] == reloc + 0x1e0 and
                c["prism_boot_stage"] == reloc + 0x1e4 and
                memory_end == reloc + 0x1e8 and end == start + 0x200,
                "restart BSS layout")
    else:
        require(start == reloc, "legacy relocation base")


def validate(out, rom_path, tmp, v7a=False, v7b=False, v7c=False, v7d=False, v7e=False, v7f=False,
             v7g=False, v7h=False, v7i=False, v7j=False, v7k=False):
    selected_series = (v7a, v7b, v7c, v7d, v7e, v7f, v7g, v7h, v7i, v7j, v7k)
    require(sum(selected_series) <= 1, "select one diagnostic")
    rom = rom_path.read_bytes()
    require(len(rom) == 32 << 20 and sha256(rom).hexdigest() == ROM_HASH, "ROM1 identity")
    require(sum(struct.unpack_from("<65536I", rom, 0xa0000)) & 0xffffffff == 0x3cd7c83b,
            "firmware signature (65,536 little-endian words)")
    variant = next((v for v, selected in zip((V7, V7B, V7C, V7D, V7E, V7F, V7G, V7H, V7I, V7J, V7K), selected_series)
                    if selected), None)
    series = variant.split("-")[0] if variant else None
    core = out / (f"prism-{series}-core.elf" if series else "prism-core.elf")
    c, payload, memory_end = check_elf(core, CORE, tmp / "core.raw")
    require(payload == core.with_suffix(".bin").read_bytes(), "inner ELF/payload identity")
    expected = {"v7k": V7K_PAYLOAD_HASH, "v7j": V7J_PAYLOAD_HASH, "v7i": V7I_PAYLOAD_HASH,
                "v7h": V7H_PAYLOAD_HASH, "v7g": V7G_PAYLOAD_HASH,
                "v7f": V7F_PAYLOAD_HASH, "v7e": V7E_PAYLOAD_HASH,
                "v7d": V7D_PAYLOAD_HASH, "v7c": V7C_PAYLOAD_HASH,
                "v7b": V7B_PAYLOAD_HASH, "v7a": V7_PAYLOAD_HASH, None: PAYLOAD_HASH}[series]
    require(sha256(payload).hexdigest() == expected, "inner ELF/payload identity")
    check_layout(c, len(payload), memory_end, any(selected_series[1:]), v7g or v7h or v7i or v7j or v7k)
    user_start, user_length = struct.unpack_from("<II", rom, 0xee388)
    require(user_start == CORE and c["_bss_end"] <= user_start + user_length,
            "core exceeds Canon user memory described by cstart")
    for name in ("copy_and_restart", "my_init_task", "boot_pre_init_task", "boot_post_init_task"):
        require(CORE <= c[name] < CORE + len(payload), f"inner hook boundary: {name}")
    for name, addr in {"pre_cstart_func": 0xfe0ee2dd, "cstart": CSTART | 1,
                       "init_task": 0xfe0ee525, "create_init_task": 0xfe3f3fc8,
                       "bzero32": 0xfe3f4518, "msleep": 0xfe3f4500,
                       "task_create": 0xfe3f4478}.items():
        require(c[name] == addr, f"{name}: linked address / interworking state")
    if variant in (V7B, V7C, V7D, V7E, V7F, V7G, V7H, V7I, V7J, V7K):
        marker = INNER_MARKERS[variant]
        checks = {V7B: check_restart, V7C: check_bss_cleared, V7D: check_rom_copied,
                  V7E: check_branches_patched, V7F: check_cache_returned, V7G: check_relocated_startup,
                  V7H: check_create_entry, V7I: check_init_entry, V7J: check_pre_init,
                  V7K: check_post_init}
        checks[variant](c, payload)
        transfer = check_loader(out, tmp, variant, payload)
        check_manifest(out, payload, (out / f"prism-{variant}.bin").read_bytes(), variant)
        print(f"{series} core  {len(payload)} bytes  SHA-256 {sha256(payload).hexdigest()}")
        print(f"ARM transfer {transfer:#010x}, BLX {transfer+4:#010x}, _start {CORE:#010x}")
        for name in ("copy_and_restart", marker, marker + "_end", "_bss_start",
                     "_reloc", "_bss_end", "sync_caches"):
            print(f"{name} {c[name]:#010x}")
        print(f"relocation end (exclusive) {c['_reloc'] + 0x1e0:#010x}")
    elif v7a:
        check_inner(c, payload)
        transfer = check_loader(out, tmp, V7, payload)
    else:
        transfer = None
        for variant in MARKERS:
            check_loader(out, tmp, variant, payload)
    check_fixups(rom, c, core, tmp, transfer)


def check_loader(out, tmp, variant, payload):
    s, raw, end = check_elf(out / f"{variant}.elf", LOADER, tmp / "outer.raw")
    image = (out / f"prism-{variant}.bin").read_bytes()
    require(len(image) == len(raw) and len(image) % 32 == 0 and
            LOADER + len(image) == s["autoexec_bin_checksum_end"] == end, "loader bounds")
    require(s["autoexec_bin_footer"] == end - 8 and raw[-8:] == struct.pack("<II", 0xe12fff13, 0xcccccccc),
            "linked footer and checksum placeholder")
    require(raw[:-4] == image[:-4], "package differs from ELF outside the checksum")
    require(reduce(operator.xor, (w for w, in struct.iter_unpack("<I", image)), 0) == 0,
            "package XOR checksum")
    require(LOADER <= s["blob_start"] < s["blob_end"] <= end - 8 and
            s["blob_start"] % 4 == s["blob_end"] % 4 == 0 and
            image[s["blob_start"]-LOADER:s["blob_end"]-LOADER] == payload, "embedded payload")
    reset = s["reset"] - LOADER
    require(struct.unpack_from("<3I", image, reset) == (0xe12fff13, end-8, FW), "footer fallback")
    require(struct.unpack_from("<4I", image, s["checksum_area"] - LOADER) ==
            (LOADER, end, FW, 0), "checksum range / fallback")
    # Exact footer gate. Its PC-relative ADD points at BX R3 itself.
    target = (s["load_ok"] - (s["reset"] - 4 + 8)) // 4
    require(struct.unpack_from("<5I", image, reset - 20) ==
            (0xe28f400c, 0xe894000e, 0xe5920000, 0xe1500001, 0x0a000000 | (target & 0xffffff)),
            "footer comparison / success branch")
    require(s["prism_entry"] == s["xor_check"], "entry checkpoint")
    if variant in INNER_MARKERS:
        require(not set(MARKERS.values()).intersection(s) and
                not set(INNER_MARKERS.values()).intersection(s),
                "unexpected outer checkpoint")
        if variant != V7:
            # Initial MRS through MSR, with no inner stack operations.
            entry = s["prism_entry"] - LOADER
            pulse = marker_bytes(True)
            gap, short = pulse[16:44], pulse[44:72]
            expected = pulse[4:16] + short + gap + pulse[-8:-4]
            require(image[entry:reset-20] == expected, "outer short pulse / dark gap")
            sequences = inner_sequences()
            require(all(image.count(data) == int(v == variant) for v, data in sequences.items()),
                    "unexpected downstream marker")
            require(image.count(f"\nProject Prism {variant} | Canon 5DS 1.1.4\n".encode()) == 1,
                    f"{variant} package banner")
        transfer = s["prism_transfer"] - LOADER
        require(word(image, transfer - 4) == 0xe12fff34 and
                word(image, transfer + 8) == 0xeafffffe, "cache call / return loop")
        start = s["cstart"] - LOADER
        require(word(image, start + 0x20) == 0xe59f2208 and
                word(image, start + 0x24) == 0xe1530002 and
                word(image, start + 0x28) == 0x0a00005f and
                word(image, start + 0x230) == 0x3cd7c83b, "signature guard")
        require(word(image, s["sync_caches"] - LOADER) == 0xe92d41f0 and
                struct.unpack_from("<3I", image, start + 0x278) ==
                (s["blob_start"], s["blob_end"], s["sync_caches"]), "copy bounds / cache stack")
        check_transfer(image, transfer)
    else:
        check_v6_marker(s, image, variant)
    digest = sha256(image).hexdigest()
    require(digest == REVIEW_HASHES[variant], f"{variant}: reviewed candidate digest")
    print(f"{variant}  {len(image)} bytes  SHA-256 {digest}")
    return s.get("prism_transfer")


def check_transfer(image, finish):
    load = word(image, finish)
    require(load >> 12 == 0xe59f3 and word(image, finish + 8 + (load & 0xfff)) == CORE
            and word(image, finish + 4) == 0xe12fff33, "handoff must load CORE and BLX R3")


def check_v6_marker(s, image, variant):
    marker = MARKERS[variant]
    require(set(MARKERS.values()).intersection(s) == {marker}, "stage-specific checkpoint symbol")
    start = s[marker] - LOADER
    finish = s[marker + "_end"] - LOADER
    require(word(image, start) == 0xe10f0000 and word(image, finish - 4) == 0xe128f000,
            "marker status save / restore")
    if variant == "v6a-xor":
        require(struct.unpack_from("<II", image, start - 8) == (0xe35b0000, 0x112fff1a),
                "XOR marker must follow CMP and BXNE to the fallback")
        jump = (s["cstart"] - (LOADER + finish + 8)) // 4
        require(word(image, finish) == 0xea000000 | (jump & 0xffffff), "XOR success continuation")
    elif variant == "v6b-signature":
        entry = s["cstart"] - LOADER
        signature = word(image, entry + 0x20)
        require(signature >> 12 == 0xe59f2 and
                word(image, entry + 0x28 + (signature & 0xfff)) == 0x3cd7c83b,
                "expected ROM signature literal")
        jump = (start - (entry + 0x28 + 8)) // 4
        require(struct.unpack_from("<II", image, entry + 0x24) ==
                (0xe1530002, 0x0a000000 | (jump & 0xffffff)), "signature success branch")
    else:
        check_transfer(image, finish)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("rom", type=Path)
    series = parser.add_mutually_exclusive_group()
    series.add_argument("--v7a", action="store_true")
    series.add_argument("--v7b", action="store_true")
    series.add_argument("--v7c", action="store_true")
    series.add_argument("--v7d", action="store_true")
    series.add_argument("--v7e", action="store_true")
    series.add_argument("--v7f", action="store_true")
    series.add_argument("--v7g", action="store_true")
    series.add_argument("--v7h", action="store_true")
    series.add_argument("--v7i", action="store_true")
    series.add_argument("--v7j", action="store_true")
    series.add_argument("--v7k", action="store_true")
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as scratch:
            validate(args.out, args.rom, Path(scratch), args.v7a, args.v7b, args.v7c, args.v7d, args.v7e,
                     args.v7f, args.v7g, args.v7h, args.v7i, args.v7j, args.v7k)
    except (ValueError, KeyError, OSError, struct.error, subprocess.SubprocessError) as exc:
        sys.exit(f"FAIL: {exc}")
