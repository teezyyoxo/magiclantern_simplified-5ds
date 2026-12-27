# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V20. Exercise the new cases and replay earlier schedules on V20."""
from pathlib import Path
import sys

import test_cached_power
import test_file_busy
import test_inline_timer
import test_v19
import verify_v20 as profile


def main(out, rom_path, dest=None, *, profile=profile):
    for test in (test_file_busy, test_cached_power, test_inline_timer):
        print("RUN", test.__name__, flush=True)
        test.main(out, rom_path, dest, profile=profile)
    test_v19.main(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
