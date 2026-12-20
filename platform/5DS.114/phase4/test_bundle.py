"""Negative controls against a copy of the verified Phase 4 binaries."""
from pathlib import Path
import sys
import tempfile
import unittest

import verify


class BundleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.files = verify.pinned(BUNDLE)
        for name, data in self.files.items():
            (self.out / name).write_bytes(data)

    def reject(self, name, *offsets):
        altered = bytearray(self.files[name])
        for offset in offsets:
            altered[offset] ^= 1
        (self.out / name).write_bytes(altered)
        with self.assertRaisesRegex(ValueError, "digest"):
            verify.pinned(self.out)

    def test_task_entry(self):
        self.reject("phase4.bin", 0xc88 + 4)

    def test_task_stack(self):
        self.reject("phase4.bin", 0xc88 + 12)

    def test_checksum(self):
        self.reject(verify.IMAGE, -1)

    def test_xor_neutral(self):
        self.reject(verify.IMAGE, 0xc0, 0xc4)

    def test_truncated_payload(self):
        (self.out / "phase4.bin").write_bytes(self.files["phase4.bin"][:-4])
        with self.assertRaisesRegex(ValueError, "digest"):
            verify.pinned(self.out)

    def test_coordinated_edit(self):
        for name, start in (("phase4.bin", 0), (verify.IMAGE, 0xc0)):
            altered = bytearray(self.files[name])
            altered[start] ^= 1
            altered[start + 4] ^= 1
            (self.out / name).write_bytes(altered)
        with self.assertRaisesRegex(ValueError, "digest"):
            verify.pinned(self.out)


if __name__ == "__main__":
    BUNDLE = Path(sys.argv.pop(1))
    unittest.main()
