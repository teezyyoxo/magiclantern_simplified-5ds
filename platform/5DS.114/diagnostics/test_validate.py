"""Regression checks for corrupted or mismatched review inputs."""
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

import validate as v


class BundleTests(unittest.TestCase):
    v7a = False
    v7b = False
    v7c = False
    v7d = False
    v7e = False
    v7f = False
    v7g = False
    v7h = False
    v7i = False
    v7j = False
    v7k = False

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.tmp = Path(scratch.name)
        self.bundle = self.tmp / "bundle"
        shutil.copytree(Path(os.environ.get("OUT", v.KIT / "review-v6")), self.bundle)
        self.rom = Path(os.environ.get("ROM", Path.home() /
                        "GitHub/teezyyoxo/prism/research/5ds/roms/1.1.4/ROM1.BIN"))

    def corrupt(self, name, offset):
        path = self.bundle / name
        data = bytearray(path.read_bytes())
        data[offset] ^= 1
        path.write_bytes(data)

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            v.validate(self.bundle, self.rom, self.tmp, self.v7a, self.v7b, self.v7c, self.v7d,
                       self.v7e, self.v7f, self.v7g, self.v7h, self.v7i, self.v7j, self.v7k)


class ValidatorTests(BundleTests):
    def test_wrong_checksum_word(self):
        self.corrupt("prism-v6a-xor.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral_edit_to_packaged_code(self):
        self.corrupt("prism-v6a-xor.bin", 4)
        self.corrupt("prism-v6a-xor.bin", 8)
        self.reject("differs from ELF")

    def test_other_inner_payload(self):
        self.corrupt("prism-core.bin", 8)
        self.reject("payload identity")

    def test_wrong_elf_entry_mode(self):
        self.corrupt("v6a-xor.elf", 24)
        self.reject("entry or program headers")

    def test_truncated_rom(self):
        self.rom = self.tmp / "fixture"
        self.rom.write_bytes(bytes(128))
        self.reject("ROM1 identity")

    def test_blx_uses_word_aligned_pc(self):
        self.assertEqual(v.decode_thumb(bytes.fromhex("00f000e8"), 0, 0x102), ("blx", 0x104))


class V7Tests(BundleTests):
    v7a = True

    def test_inner_marker(self):
        symbols, payload, _ = v.check_elf(self.bundle / "prism-v7a-core.elf", v.CORE, self.tmp / "raw")
        v.check_inner(symbols, payload)
        for offset in (0, 4, 8, 0x20, 0x3c, 0x74, 0xac, 0xb0, 0xb4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "inner"):
                changed = bytearray(payload)
                changed[offset] ^= 1
                v.check_inner(symbols, changed)
        symbols["prism_inner_entry"] += 4
        with self.assertRaisesRegex(ValueError, "marker location"):
            v.check_inner(symbols, payload)

    def test_arm_transfer(self):
        symbols, image, _ = v.check_elf(self.bundle / "v7a-entry.elf", v.LOADER, self.tmp / "raw")
        start = symbols["prism_transfer"] - v.LOADER
        v.check_transfer(image, start)
        for offset in (start, start + 4, start + 8 + (v.word(image, start) & 0xfff)):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "handoff"):
                changed = bytearray(image)
                changed[offset] ^= 1
                v.check_transfer(changed, start)

    def test_thumb_entry_rejected(self):
        self.corrupt("prism-v7a-core.elf", 24)
        self.reject("entry or program headers")

    def test_changed_inner_image(self):
        self.corrupt("prism-v7a-core.bin", 0)
        self.reject("payload identity")

    def test_corrupt_checksum(self):
        self.corrupt("prism-v7a-entry.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral_inner_change(self):
        for offset in (0x100, 0x104):
            self.corrupt("prism-v7a-entry.bin", offset)
        self.reject("differs from ELF")


class V7bTests(unittest.TestCase):
    """Synthetic ARM fixtures. No toolchain, proprietary input or card required."""
    def setUp(self):
        self.c = {"_start": v.CORE, "copy_and_restart": v.CORE + 16,
                  "_bss_start": v.CORE + 320, "_bss_end": v.CORE + 832,
                  "prism_restart_entry": v.CORE + 16, "prism_restart_entry_end": v.CORE + 252}
        # B +8 from PC, marker, synthetic LDR literal for the BSS setup.
        self.data = bytearray(struct.pack("<4I", 0xea000002, 0, 0, 0) +
                              v.marker_bytes(True) + struct.pack("<III", 0xe59f3000, 0, self.c["_bss_start"]))

    def test_layout(self):
        v.check_restart(self.c, self.data)
        for name in ("_start", "copy_and_restart", "prism_restart_entry", "prism_restart_entry_end"):
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_restart(dict(self.c, **{name: self.c[name] + 4}), self.data)
        with self.assertRaisesRegex(ValueError, "location"):
            v.check_restart(dict(self.c, copy_and_restart=v.CORE + 17), self.data)

    def test_branch_and_continuation(self):
        for offset, instruction in [(0, 0xeb000002), (0, 0xea000003), (0, 0x1a000002),
                                    (252, 0xeafffffe), (252, 0xe12fff1e),
                                    (252, 0xe59ff000), (260, 0xdeadbeef)]:
            with self.subTest(op=instruction), self.assertRaises(ValueError):
                data = self.data.copy()
                struct.pack_into("<I", data, offset, instruction)
                v.check_restart(self.c, data)

    def test_every_instruction(self):
        for offset in range(16, 252, 4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "preservation"):
                data = self.data.copy()
                data[offset] ^= 1
                v.check_restart(self.c, data)

    def test_sequence(self):
        # Verify the count literals and levels independently of marker_bytes.
        marker = self.data[16:252]
        self.assertEqual([v.word(marker, off) for off in range(32, 216, 28)],
                         [0xe3a02402, 0xe3a02502, 0xe3a02502, 0xe3a02506,
                          0xe3a02502, 0xe3a02502, 0xe3a02502])
        self.assertEqual([v.word(marker, off) for off in range(16, 216, 28)],
                         [0xe3002003, 0xe3002002] * 4)
        struct.pack_into("<I", self.data, 16 + 60, 0xe3a02506)
        with self.assertRaisesRegex(ValueError, "pulse"):
            v.check_restart(self.c, self.data)

    def test_other_probe(self):
        with self.assertRaisesRegex(ValueError, "V7a"):
            v.check_restart(dict(self.c, prism_inner_entry=v.CORE), self.data)
        with self.assertRaisesRegex(ValueError, "V7a"):
            v.check_restart(self.c, self.data + v.marker_bytes(False))
        with self.assertRaisesRegex(ValueError, "preservation"):
            v.check_restart(self.c, self.data + v.marker_bytes(True))

    def test_restart_bss_layout(self):
        start = self.c["_bss_start"]
        c = dict(self.c, ml_reserved_mem=start, _reloc=start + 4,
                 ml_used_mem=start + 0x1e4, prism_boot_stage=start + 0x1e8)
        end = start + 0x1ec
        v.check_layout(c, 320, end, True)
        for name in ("_bss_start", "_bss_end", "ml_reserved_mem", "_reloc",
                     "ml_used_mem", "prism_boot_stage"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.check_layout(dict(c, **{name: c[name] - 4}), 320, end, True)
        with self.assertRaises(ValueError):
            v.check_layout(c, 320, end, False)

    def test_review_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "SHA256SUMS"
            path.write_text("0" * 64 + "  prism-v7b-restart.bin\n")
            with self.assertRaisesRegex(ValueError, "manifest"):
                v.check_manifest(path.parent, self.data, self.data)


class V7cTests(unittest.TestCase):
    """Synthetic clear loop with no proprietary inputs or external tools."""
    def setUp(self):
        self.c = dict(_start=v.CORE, copy_and_restart=v.CORE + 16,
                      prism_bss_cleared=v.CORE + 36, prism_bss_cleared_end=v.CORE + 272,
                      _bss_start=v.CORE + 448, _bss_end=v.CORE + 960, _reloc=v.CORE + 452)
        self.data = bytearray(448)
        struct.pack_into("<I", self.data, 0, 0xea000002)
        struct.pack_into("<5I", self.data, 16, 0xe59f318c, 0xe3a01000, 0xe59f2188,
                         0xe1530002, 0x3a00005a)
        self.data[36:272] = v.marker_bytes(True, post_bss=True)
        struct.pack_into("<I", self.data, 272, 0xe59f4094)
        struct.pack_into("<2I", self.data, 400, 0xe4831004, 0xeaffffa0)
        struct.pack_into("<3I", self.data, 420, self.c["_bss_start"],
                         self.c["_bss_end"], self.c["_reloc"])

    def test_location_and_bounds(self):
        v.check_bss_cleared(self.c, self.data)
        for name in self.c:
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_bss_cleared(dict(self.c, **{name: self.c[name] + 4}), self.data)

    def test_loop_control_and_copy(self):
        for offset in [0, 16, 20, 24, 28, 32, 272, 400, 404, 420, 424, 428]:
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                data = self.data.copy()
                data[offset] ^= 1
                v.check_bss_cleared(self.c, data)

    def test_skip_clear(self):
        # Replace BCC with NOP. The marker would fire without a single store.
        struct.pack_into("<I", self.data, 32, 0xe320f000)
        with self.assertRaisesRegex(ValueError, "BSS loop"):
            v.check_bss_cleared(self.c, self.data)

    def test_sequence(self):
        marker = self.data[36:272]
        self.assertEqual([v.word(marker, i) for i in range(32, 216, 28)],
                         [0xe3a02402, 0xe3a02506] + [0xe3a02502] * 5)
        self.assertEqual([v.word(marker, i) for i in range(16, 216, 28)],
                         [0xe3002003, 0xe3002002] * 4)
        self.data[36:272] = v.marker_bytes(True)
        with self.assertRaisesRegex(ValueError, "competing"):
            v.check_bss_cleared(self.c, self.data)

    def test_every_instruction(self):
        for offset in range(36, 272, 4):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "preservation"):
                data = self.data.copy()
                data[offset] ^= 1
                v.check_bss_cleared(self.c, data)

    def test_competing_marker(self):
        for probe in ("prism_inner_entry", "prism_restart_entry"):
            with self.subTest(probe=probe), self.assertRaisesRegex(ValueError, "competing"):
                v.check_bss_cleared(dict(self.c, **{probe: v.CORE}), self.data)
        with self.assertRaisesRegex(ValueError, "preservation"):
            v.check_bss_cleared(self.c, self.data + self.data[36:272])


class V7dTests(unittest.TestCase):
    """Synthetic control flow, with no ROM data or card access."""
    def setUp(self):
        self.c = dict(_start=v.CORE, copy_and_restart=v.CORE + 0x100,
                      prism_rom_copied=v.CORE + 0x14c, prism_rom_copied_end=v.CORE + 0x238,
                      _bss_start=v.CORE + 0x300, _bss_end=v.CORE + 0x500,
                      _reloc=v.CORE + 0x304, patch_thumb_branch=v.CORE + 0x40)
        self.data = bytearray(0x300)
        struct.pack_into("<I", self.data, 0, 0xea00003e)
        struct.pack_into("<19I", self.data, 0x100,
                         0xe59f318c, 0xe3a01000, 0xe59f2188, 0xe1530002, 0x3a00005a,
                         0xe59f4180, 0xe59f3180, 0xe1a02004, 0xe59f117c,
                         0xe4930004, 0xe4820004, 0xe1530001, 0x1afffffb,
                         0xe59f316c, 0xe59f216c, 0xe3c33001, 0xe28310a0, 0xe1530001, 0x1a00004e)
        self.data[0x14c:0x238] = v.marker_bytes(True, post_copy=True)
        struct.pack_into("<4I", self.data, 0x238, 0xe59f0070, 0xe2841d05, 0xe3811001, 0xebffff7d)
        struct.pack_into("<5I", self.data, 0x280, 0xe4831004, 0xeaffffa0,
                         0xe4930004, 0xe5a20004, 0xeaffffab)
        struct.pack_into("<8I", self.data, 0x294, self.c["_bss_start"], self.c["_bss_end"],
                         self.c["_reloc"], 0xfe0a0000, 0xfe0a0140, 0xfe0ee2fd,
                         self.c["_reloc"] + 0x13c, 0xfe0a00fe)

    def test_symbols_and_placement(self):
        v.check_rom_copied(self.c, self.data)
        for name in self.c:
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_rom_copied(dict(self.c, **{name: self.c[name] + 4}), self.data)

    def test_loop_instructions_and_literals(self):
        for off in [0, *range(0x100, 0x14c, 4), *range(0x280, 0x2b4, 4)]:
            data = self.data.copy()
            data[off] ^= 1
            with self.subTest(offset=off), self.assertRaises(ValueError):
                v.check_rom_copied(self.c, data)

    def test_skip_second_copy(self):
        struct.pack_into("<I", self.data, 0x148, 0xe320f000)
        with self.assertRaisesRegex(ValueError, "ROM copy loops"):
            v.check_rom_copied(self.c, self.data)

    def test_every_instruction_and_continuation(self):
        for off in range(0x14c, 0x248, 4):
            data = self.data.copy()
            data[off] ^= 1
            with self.subTest(offset=off), self.assertRaises(ValueError):
                v.check_rom_copied(self.c, data)

    def test_delay_and_levels(self):
        marker = self.data[0x14c:0x238]
        self.assertEqual([v.word(marker, i) for i in range(32, 216, 28)],
                         [0xe3a02402] + [0xe3a02502] * 4 + [0xe3a02506, 0xe3a02502])
        self.assertEqual([v.word(marker, i) for i in range(16, 216, 28)],
                         [0xe3002003, 0xe3002002] * 4)

    def test_other_markers(self):
        for probe in (v.marker_bytes(False), v.marker_bytes(True), v.marker_bytes(True, post_bss=True),
                      v.marker_bytes(True, post_copy=True)):
            with self.assertRaises(ValueError):
                v.check_rom_copied(self.c, self.data + probe)


class V7bBundleTests(BundleTests):
    v7b = True
    variant = v.V7B
    core = "prism-v7b-core"
    marker = "prism_restart_entry"
    check = staticmethod(v.check_restart)

    def test_linked_probe(self):
        s, raw, _ = v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")
        self.check(s, raw)
        for pc in (v.CORE, s["copy_and_restart"], s[self.marker], s[self.marker + "_end"] - 4):
            data = bytearray(raw)
            data[pc - v.CORE] ^= 1
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)

    def test_thumb_entry(self):
        self.corrupt(self.core + ".elf", 24)
        self.reject("entry or program headers")

    def test_payload(self):
        self.corrupt(self.core + ".bin", 0)
        self.reject("payload identity")

    def test_checksum(self):
        self.corrupt(f"prism-{self.variant}.bin", -1)
        self.reject("XOR checksum")

    def test_xor_neutral(self):
        for offset in (4, 8):
            self.corrupt(f"prism-{self.variant}.bin", offset)
        self.reject("differs from ELF")

    def test_manifest(self):
        self.corrupt("SHA256SUMS", 0)
        self.reject("manifest mismatch")

    def test_changed_loader_and_receipt(self):
        # A coordinated XOR-neutral edit to the ELF, image and local digest
        # must still fail against the independently reviewed package.
        elf = self.bundle / (self.variant + ".elf")
        image = self.bundle / f"prism-{self.variant}.bin"
        phoff = v.word(elf.read_bytes(), 28)
        load = v.word(elf.read_bytes(), phoff + 4)
        for offset in (0xbc, 0xc0):
            self.corrupt(elf.name, load + offset)
            self.corrupt(image.name, offset)
        manifest = self.bundle / "SHA256SUMS"
        manifest.write_text(manifest.read_text().replace(
            v.REVIEW_HASHES[self.variant], v.sha256(image.read_bytes()).hexdigest()))
        self.reject("reviewed candidate digest")


class V7cBundleTests(V7bBundleTests):
    v7b = False
    v7c = True
    variant = v.V7C
    core = "prism-v7c-core"
    marker = "prism_bss_cleared"
    check = staticmethod(v.check_bss_cleared)

    def test_linked_loop(self):
        s, raw, _ = v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")
        for pc in (s[self.marker] - 4, s[self.marker + "_end"] + 0x80,
                   s[self.marker + "_end"] + 0x84):
            data = bytearray(raw)
            data[pc - v.CORE] ^= 1
            with self.subTest(pc=pc), self.assertRaisesRegex(ValueError, "BSS loop"):
                self.check(s, data)


class V7dBundleTests(V7bBundleTests):
    v7b = False
    v7d = True
    variant = v.V7D
    core = "prism-v7d-core"
    marker = "prism_rom_copied"
    check = staticmethod(v.check_rom_copied)

    def test_linked_copy_stores_and_first_patch(self):
        s, raw, _ = v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")
        end = s[self.marker + "_end"]
        for pc in (s[self.marker] - 0x24, end + 0x54, end + 12):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc - v.CORE, 0xe320f000)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)


class PatchFixture(unittest.TestCase):
    """Synthetic ARM layout with four calls before the probe, no firmware data."""
    def setUp(self):
        self.c = dict(_start=v.CORE, copy_and_restart=v.CORE + 0x100,
                      prism_branches_patched=v.CORE + 0x180, prism_branches_patched_end=v.CORE + 0x26c,
                      _bss_start=v.CORE + 0x300, _bss_end=v.CORE + 0x500, _reloc=v.CORE + 0x304,
                      patch_thumb_branch=v.CORE + 0x40, my_pre_cstart_func=v.CORE + 0x30,
                      my_bzero32=v.CORE + 0x20, my_create_init_task=v.CORE + 0x10,
                      sync_caches=v.CORE + 0x2d0)
        self.data = bytearray(0x300)
        struct.pack_into("<I", self.data, 0, 0xea00003e)
        struct.pack_into("<19I", self.data, 0x100,
                         0xe59f318c, 0xe3a01000, 0xe59f2188, 0xe1530002, 0x3a00005a,
                         0xe59f4180, 0xe59f3180, 0xe1a02004, 0xe59f117c,
                         0xe4930004, 0xe4820004, 0xe1530001, 0x1afffffb,
                         0xe59f316c, 0xe59f216c, 0xe3c33001, 0xe28310a0, 0xe1530001, 0x1a00004e)
        struct.pack_into("<13I", self.data, 0x14c, 0xe59f015c, 0xe2841d05, 0xe3811001, 0xebffffb8,
                         0xe59f1150, 0xe59f0150, 0xebffffb5, 0xe59f114c, 0xe59f014c, 0xebffffb2,
                         0xe59f1148, 0xe59f0148, 0xebffffaf)
        self.data[0x180:0x26c] = v.marker_bytes(True, post_patch=True)
        struct.pack_into("<10I", self.data, 0x26c, 0xe59f3058, 0xe284400d, 0xe12fff33, 0xe12fff34,
                         0xeafffffe, 0xe4831004, 0xeaffffa0, 0xe4930004, 0xe5a20004, 0xeaffffab)
        struct.pack_into("<15I", self.data, 0x294, self.c["_bss_start"], self.c["_bss_end"],
                         self.c["_reloc"], 0xfe0a0000, 0xfe0a0140, 0xfe0ee2fd,
                         self.c["_reloc"] + 0x13c, 0xfe0a00fe, self.c["my_pre_cstart_func"],
                         0xfe0a00a4, self.c["my_bzero32"], 0xfe0ee31a, self.c["my_create_init_task"],
                         0xfe0ee36e, self.c["sync_caches"])


class V7eTests(PatchFixture):
    def test_all_symbols(self):
        v.check_branches_patched(self.c, self.data)
        for name in self.c:
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_branches_patched(dict(self.c, **{name: self.c[name] + 4}), self.data)

    def test_each_instruction_and_literal(self):
        for off in [0, *range(0x100, 0x2d0, 4)]:
            data = self.data.copy()
            data[off] ^= 1
            with self.subTest(offset=off), self.assertRaises(ValueError):
                v.check_branches_patched(self.c, data)

    def test_skipped_patch(self):
        for off in (0x158, 0x164, 0x170, 0x17c):
            data = self.data.copy()
            struct.pack_into("<I", data, off, 0xe320f000)
            with self.subTest(offset=off), self.assertRaisesRegex(ValueError, "four patch calls"):
                v.check_branches_patched(self.c, data)

    def test_competing_markers(self):
        for probe in (v.marker_bytes(False), v.marker_bytes(True), v.marker_bytes(True, post_bss=True),
                      v.marker_bytes(True, post_copy=True), v.marker_bytes(True, post_patch=True)):
            with self.assertRaises(ValueError):
                v.check_branches_patched(self.c, self.data + probe)

    def test_delay_and_levels(self):
        probe = self.data[0x180:0x26c]
        self.assertEqual([v.word(probe, i) for i in range(32, 216, 28)],
                         [0xe3a02401, 0xe3a02506, 0xe3a02502, 0xe3a02502,
                          0xe3a02502, 0xe3a02506, 0xe3a02502])
        self.assertEqual([v.word(probe, i) for i in range(16, 216, 28)],
                         [0xe3002003, 0xe3002002] * 4)

    def test_cache_must_follow(self):
        struct.pack_into("<I", self.data, 0x274, 0xe12fff34)
        with self.assertRaisesRegex(ValueError, "cache synchronization"):
            v.check_branches_patched(self.c, self.data)


class V7eBundleTests(V7bBundleTests):
    v7b = False
    v7e = True
    variant = v.V7E
    core = "prism-v7e-core"
    marker = "prism_branches_patched"
    check = staticmethod(v.check_branches_patched)

    def test_linked_patch_calls_and_cache(self):
        s, raw, _ = v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")
        for pc in [*(s[self.marker] - n for n in (40, 28, 16, 4)), s[self.marker + "_end"] + 8]:
            data = bytearray(raw)
            struct.pack_into("<I", data, pc - v.CORE, 0xe320f000)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)


class V7fTests(PatchFixture):
    def setUp(self):
        super().setUp()
        del self.c["prism_branches_patched"], self.c["prism_branches_patched_end"]
        self.c.update(prism_cache_returned=v.CORE + 0x188, prism_cache_returned_end=v.CORE + 0x274,
                      _bss_start=v.CORE + 0x400, _bss_end=v.CORE + 0x600, _reloc=v.CORE + 0x404)
        self.data.extend(bytes(0x100))
        struct.pack_into("<2I", self.data, 0x180, 0xe59f3144, 0xe12fff33)
        self.data[0x188:0x274] = v.marker_bytes(True, post_sync=True)
        struct.pack_into("<3I", self.data, 0x274, 0xe284400d, 0xe12fff34, 0xeafffffe)
        struct.pack_into("<3I", self.data, 0x294, self.c["_bss_start"], self.c["_bss_end"], self.c["_reloc"])
        struct.pack_into("<I", self.data, 0x2ac, self.c["_reloc"] + 0x13c)
        struct.pack_into("<I", self.data, 0x2d0, 0xe92d41f0)
        struct.pack_into("<I", self.data, 0x384, 0xe8bd81f0)

    def test_symbols_and_bounds(self):
        v.check_cache_returned(self.c, self.data)
        for name, addr in self.c.items():
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_cache_returned(dict(self.c, **{name: addr + 4}), self.data)
        with self.assertRaisesRegex(ValueError, "cache save"):
            v.check_cache_returned(self.c, self.data[:0x384])

    def test_each_instruction_and_literal(self):
        for off in [0, *range(0x100, 0x2d4, 4), 0x384]:
            data = self.data.copy()
            data[off] ^= 1
            with self.subTest(offset=off), self.assertRaises(ValueError):
                v.check_cache_returned(self.c, data)

    def test_skipped_call_or_return(self):
        for off in (0x158, 0x164, 0x170, 0x17c, 0x184, 0x384):
            data = self.data.copy()
            struct.pack_into("<I", data, off, 0xe320f000)
            with self.subTest(offset=off), self.assertRaises(ValueError):
                v.check_cache_returned(self.c, data)

    def test_competing_markers(self):
        for variant, probe in v.inner_sequences().items():
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                v.check_cache_returned(self.c, self.data + probe)
        with self.assertRaisesRegex(ValueError, "competing"):
            v.check_cache_returned(dict(self.c, prism_branches_patched=v.CORE), self.data)

    def test_short_long_long(self):
        probe = self.data[0x188:0x274]
        self.assertEqual([v.word(probe, i) for i in range(32, 216, 28)],
                         [0xe3a02401, 0xe3a02502, 0xe3a02502, 0xe3a02506,
                          0xe3a02502, 0xe3a02506, 0xe3a02502])
        self.assertEqual([v.word(probe, i) for i in range(16, 216, 28)], [0xe3002003, 0xe3002002] * 4)

    def test_thumb_entry(self):
        struct.pack_into("<I", self.data, 0x274, 0xe284400c)
        with self.assertRaisesRegex(ValueError, "Thumb transfer"):
            v.check_cache_returned(self.c, self.data)


class V7fBundleTests(V7bBundleTests):
    v7b = False
    v7f = True
    variant = v.V7F
    core = "prism-v7f-core"
    marker = "prism_cache_returned"
    check = staticmethod(v.check_cache_returned)

    def test_linked_cache_call_and_transfer(self):
        s, raw, _ = v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")
        for pc in (s[self.marker] - 4, s["sync_caches"], s["sync_caches"] + 0xb4, s[self.marker + "_end"] + 4):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc - v.CORE, 0xe320f000)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)


class V7gTests(unittest.TestCase):
    def test_stackless_marker(self):
        probe = v.inner_sequences()[v.V7G]
        self.assertEqual(len(probe), 236)
        self.assertEqual((v.word(probe, 0), v.word(probe, -4)), (0xe1a03002, 0xe1a02003))
        self.assertEqual([v.word(probe, i) for i in range(16, 216, 28)], [0xe3002003, 0xe3002002] * 4)
        self.assertEqual([v.word(probe, i) for i in range(32, 216, 28)],
                         [0xe3a02401, 0xe3a02506, 0xe3a02502, 0xe3a02506,
                          0xe3a02502, 0xe3a02502, 0xe3a02502])

    def test_relocation_first(self):
        start = v.CORE + 0x640
        c = dict(_bss_start=start, _reloc=start, _bss_end=start+0x200,
                 ml_reserved_mem=start+0x1e0, ml_used_mem=start+0x1e4, prism_boot_stage=start+0x1e8)
        v.check_layout(c, 0x640, start+0x1ec, True, True)
        for name, addr in c.items():
            with self.subTest(symbol=name), self.assertRaises(ValueError):
                v.check_layout(dict(c, **{name: addr+4}), 0x640, start+0x1ec, True, True)
        with self.assertRaises(ValueError):
            v.check_layout(c, 0x640, start+0x1ec, True)

    def test_no_earlier_signal(self):
        probes = v.inner_sequences()
        self.assertEqual(len(set(probes.values())), len(probes))
        for variant, seq in probes.items():
            if variant != v.V7G:
                self.assertNotIn(seq, probes[v.V7G])


class V7gBundleTests(V7bBundleTests):
    v7b = False
    v7g = True
    variant = v.V7G
    core = "prism-v7g-core"
    marker = "prism_relocated_startup"
    check = staticmethod(v.check_relocated_startup)

    def linked(self):
        return v.check_elf(self.bundle / (self.core + ".elf"), v.CORE, self.tmp / "core")[:2]

    def test_each_wrapper_and_restart_word(self):
        s, raw = self.linked()
        for start, size in ((s[self.marker], 248), (s["copy_and_restart"], 0xe8)):
            for off in range(start-v.CORE, start-v.CORE+size, 4):
                data = bytearray(raw)
                data[off] ^= 1
                with self.subTest(offset=off), self.assertRaises(ValueError):
                    self.check(s, data)

    def test_branch_and_transfer_symbols(self):
        s, raw = self.linked()
        for sym in (self.marker, self.marker+"_end", "prism_reloc_handoff", "my_pre_cstart_func",
                    "pre_cstart_func", "copy_and_restart", "sync_caches", "patch_thumb_branch",
                    "my_bzero32", "my_create_init_task", "_reloc", "_bss_start", "_bss_end"):
            with self.subTest(symbol=sym), self.assertRaises(ValueError):
                self.check(dict(s, **{sym: s[sym]+4}), raw)

    def test_other_marker_rejected(self):
        s, raw = self.linked()
        for variant, probe in v.inner_sequences().items():
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                self.check(s, raw + probe)

    def test_stack_access_and_lost_thumb_state(self):
        s, raw = self.linked()
        for pc, op in ((s[self.marker], 0xe92d000f), (s[self.marker+"_end"]-4, 0xe8bd000f),
                       (s[self.marker+"_end"]+8, s["pre_cstart_func"]-1),
                       (s["copy_and_restart"]+0xe4, s["_reloc"]+12)):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc-v.CORE, op)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)


class V7hTests(unittest.TestCase):
    def test_four_pulse_delays(self):
        probe = v.inner_sequences()[v.V7H]
        self.assertEqual(len(probe), 236)
        self.assertEqual([v.word(probe, i) for i in range(20, 224, 24)],
                         [0xe3a03401] + [0xe3a03502] * 6 + [0xe3a03506, 0xe3a03502])

    def test_alternating_literal_targets(self):
        probe = v.create_marker_bytes()
        for i in range(10):
            offset = 8 + i * 24
            load, store, barrier = struct.unpack_from("<3I", probe, offset)
            self.assertEqual((load >> 12, store, barrier), (0xe59f3, 0xe58c3000, 0xf57ff04f))
            self.assertEqual(0x1cc534 + offset + 8 + (load & 4095), 0x1cc8ac + 4 * (i % 2))

    def test_no_earlier_signal(self):
        for variant, probe in v.inner_sequences().items():
            if variant != v.V7H:
                self.assertNotIn(probe, v.create_marker_bytes())


class V7hBundleTests(V7gBundleTests):
    v7g = False
    v7h = True
    variant = v.V7H
    core = "prism-v7h-core"
    marker = "prism_create_entry"
    check = staticmethod(v.check_create_entry)

    def test_each_wrapper_and_restart_word(self):
        s, raw = self.linked()
        for start, stop in ((s[self.marker], s["my_pre_cstart_func"] + 12),
                            (s["copy_and_restart"], s["copy_and_restart"] + 0xf0)):
            for pc in range(start, stop, 4):
                data = bytearray(raw)
                data[pc - v.CORE] ^= 1
                with self.subTest(pc=pc), self.assertRaises(ValueError):
                    self.check(s, data)

    def test_stack_access_and_lost_thumb_state(self):
        s, raw = self.linked()
        for pc, op in ((s[self.marker], 0xe92d000f), (s[self.marker]+20, 0xe3a02000),
                       (s["my_pre_cstart_func"]+8, s["pre_cstart_func"]-1),
                       (s["copy_and_restart"]+0xe4, s["_reloc"]+12)):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc-v.CORE, op)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)

    def test_task_destinations(self):
        s, raw = self.linked()
        for name in ("my_init_task", "create_init_task"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.check(dict(s, **{name: s[name]+4}), raw)


class V7iTests(unittest.TestCase):
    def test_short_short_long_short(self):
        probe = v.inner_sequences()[v.V7I]
        self.assertEqual(len(probe), 212)
        self.assertEqual([v.word(probe, i) for i in range(20, 212, 24)],
                         [0xe3a03502] + [0xe3a03501] * 4 + [0xe3a03503] + [0xe3a03501] * 2)

    def test_alternating_literals_end_off(self):
        probe = v.create_marker_bytes(v.V7I)
        for i in range(9):
            offset = 8 + i * 24
            load, store, barrier = struct.unpack_from("<3I", probe, offset)
            self.assertEqual((load >> 12, store, barrier), (0xe59f3, 0xe58c3000, 0xf57ff04f))
            self.assertEqual(0x1cc62c + offset + 8 + (load & 4095), 0x1cc894 + 4 * (i % 2))

    def test_no_earlier_signal(self):
        for variant, probe in v.inner_sequences().items():
            if variant != v.V7I:
                self.assertNotIn(probe, v.create_marker_bytes(v.V7I))


class V7iBundleTests(V7hBundleTests):
    v7h = False
    v7i = True
    variant = v.V7I
    core = "prism-v7i-core"
    marker = "prism_init_entry"
    check = staticmethod(v.check_init_entry)

    def test_each_wrapper_and_restart_word(self):
        s, raw = self.linked()
        for start, stop in ((s["my_create_init_task"], s["my_pre_cstart_func"] + 12),
                            (s["my_init_task"], s["copy_and_restart"] + 0xf0),
                            (s["boot_pre_init_task"], s["boot_post_init_task"])):
            for pc in range(start, stop, 4):
                data = bytearray(raw)
                data[pc - v.CORE] ^= 1
                with self.subTest(pc=pc), self.assertRaises(ValueError):
                    self.check(s, data)

    def test_init_symbols_and_state(self):
        s, raw = self.linked()
        for name in ("boot_pre_init_task", "boot_post_init_task", "init_task", "prism_boot_stage"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.check(dict(s, **{name: s[name] ^ 1}), raw)


class V7jTests(unittest.TestCase):
    def test_short_long_short_short_and_dark_tail(self):
        probe = v.inner_sequences()[v.V7J]
        self.assertEqual(len(probe), 224)
        self.assertEqual([v.word(probe, i) for i in range(20, 224, 24)],
                         [0xe3a03502, 0xe3a03501, 0xe3a03501, 0xe3a03503] + [0xe3a03501] * 5)

    def test_alternating_literals_end_off(self):
        probe = v.create_marker_bytes(v.V7J)
        for i in range(9):
            offset = 8 + i * 24
            load, store, barrier = struct.unpack_from("<3I", probe, offset)
            self.assertEqual((load >> 12, store, barrier), (0xe59f3, 0xe58c3000, 0xf57ff04f))
            self.assertEqual(0x1cc89c + offset + 8 + (load & 4095), 0x1cca00 + 4 * (i % 2))

    def test_no_earlier_signal(self):
        for variant, probe in v.inner_sequences().items():
            if variant != v.V7J:
                self.assertNotIn(probe, v.create_marker_bytes(v.V7J))


class V7jBundleTests(V7iBundleTests):
    v7i = False
    v7j = True
    variant = v.V7J
    core = "prism-v7j-core"
    marker = "prism_pre_init"
    check = staticmethod(v.check_pre_init)

    def test_each_wrapper_and_restart_word(self):
        s, raw = self.linked()
        for start, stop in ((s["my_create_init_task"], s["my_pre_cstart_func"] + 12),
                            (s["my_init_task"], s["copy_and_restart"] + 0xe8),
                            (s["boot_pre_init_task"], s["boot_post_init_task"]),
                            (0x1cca00, 0x1cca08)):
            for pc in range(start, stop, 4):
                data = bytearray(raw)
                data[pc - v.CORE] ^= 1
                with self.subTest(pc=pc), self.assertRaises(ValueError):
                    self.check(s, data)

    def test_stage_store_and_hook_return(self):
        s, raw = self.linked()
        for pc in (s["boot_pre_init_task"]+8, s[self.marker+"_end"]+8, s[self.marker+"_end"]+12):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc-v.CORE, 0xe320f000)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)


class V7kTests(unittest.TestCase):
    def test_long_short_short_short_and_gaps(self):
        probe = v.inner_sequences()[v.V7K]
        self.assertEqual(len(probe), 224)
        self.assertEqual([v.word(probe, i) for i in range(20, 224, 24)],
                         [0xe3a03502, 0xe3a03503] + [0xe3a03501] * 7)

    def test_alternating_literals_end_off(self):
        probe = v.create_marker_bytes(v.V7K)
        for i in range(9):
            offset = 8 + i * 24
            load, store, barrier = struct.unpack_from("<3I", probe, offset)
            self.assertEqual((load >> 12, store, barrier), (0xe59f3, 0xe58c3000, 0xf57ff04f))
            self.assertEqual(0x1cc8cc + offset + 8 + (load & 4095), 0x1cca00 + 4 * (i % 2))

    def test_no_earlier_signal(self):
        for variant, probe in v.inner_sequences().items():
            if variant != v.V7K:
                self.assertNotIn(probe, v.create_marker_bytes(v.V7K))


class V7kBundleTests(V7iBundleTests):
    v7i = False
    v7k = True
    variant = v.V7K
    core = "prism-v7k-core"
    marker = "prism_post_init"
    check = staticmethod(v.check_post_init)

    def test_each_wrapper_and_restart_word(self):
        s, raw = self.linked()
        for start, stop in ((s["my_create_init_task"], s["my_pre_cstart_func"] + 12),
                            (s["my_init_task"], s["copy_and_restart"] + 0xe8),
                            (s["boot_pre_init_task"], s[self.marker+"_end"] + 100)):
            for pc in range(start, stop, 4):
                data = bytearray(raw)
                data[pc - v.CORE] ^= 1
                with self.subTest(pc=pc), self.assertRaises(ValueError):
                    self.check(s, data)

    def test_stock_call_result_and_hook_order(self):
        s, raw = self.linked()
        # Skip stock init, its return-value save, the post-hook, the result
        # restore, the post stage write or the completion write.
        for pc in (0x1cc6a0, 0x1cc6a8, 0x1cc6ac, 0x1cc6b0, 0x1cc8c8, 0x1cc9e0):
            data = bytearray(raw)
            struct.pack_into("<I", data, pc-v.CORE, 0xe320f000)
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                self.check(s, data)

    def test_wrong_sleep_target(self):
        s, raw = self.linked()
        with self.assertRaises(ValueError):
            self.check(dict(s, msleep=s["msleep"] + 4), raw)


if __name__ == "__main__":
    unittest.main()
