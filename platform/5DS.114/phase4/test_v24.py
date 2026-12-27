# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V24. Run the active paint tests and earlier controls on V24."""
from pathlib import Path
import sys

import test_active_paint
import test_guard_arrival
import test_guard_wake
import test_late_cancel
import test_power_bridge
import test_retirement
import test_start_cancel
import test_v21
import verify_v24


def main(out, rom_path, dest=None, *, profile=verify_v24):
    print("RUN test_active_paint on", profile.TAG, flush=True)
    test_active_paint.main(out, rom_path, dest, profile=profile)
    print("RUN test_retirement on", profile.TAG, flush=True)
    test_retirement.main(out, rom_path, dest, profile=profile)
    print("RUN test_guard_arrival on", profile.TAG, flush=True)
    test_guard_arrival.main(out, rom_path, dest, profile=profile, retire_terminal=True)
    for test in (test_guard_wake, test_start_cancel, test_late_cancel, test_power_bridge, test_v21):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
