# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V22. Resume the display during shutdown and run prior controls."""
from pathlib import Path
import sys

import test_abort_wake
import test_bridge_wake
import test_power_bridge
import test_shutdown_wake
import test_v21
import verify_v22


def main(out, rom_path, dest=None):
    for test in (test_power_bridge, test_bridge_wake, test_shutdown_wake, test_abort_wake):
        print("RUN", test.__name__, flush=True)
        test.main(out, rom_path, dest)
    test_v21.main(out, rom_path, dest, profile=verify_v22)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
