# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V23. Check cancellation, power callbacks and earlier startup controls."""
from pathlib import Path
import sys

import test_guard_arrival
import test_guard_wake
import test_late_cancel
import test_power_bridge
import test_start_cancel
import test_v21
import verify_v23


def main(out, rom_path, dest=None):
    for test in (test_guard_wake, test_guard_arrival, test_start_cancel, test_late_cancel,
                 test_power_bridge, test_v21):
        print("RUN", test.__name__, "on v23", flush=True)
        test.main(out, rom_path, dest, profile=verify_v23)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
