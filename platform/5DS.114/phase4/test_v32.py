# SPDX-License-Identifier: GPL-2.0-or-later
"""V32. Retain the V31 replay families and run the stock stage-zero continuation."""
from pathlib import Path
import sys

import test_gui_delivery
import test_gui_kernel
import test_gui_poll
import test_startup_order
import test_startup_factory
import test_gui_slots
import test_manager_failure
import test_v31
import verify_v32

GROUPS = (test_manager_failure, test_startup_factory, test_startup_order,
          test_gui_kernel, test_gui_slots, test_gui_delivery, test_gui_poll, test_v31)


def main(out, rom, dest=None, *, profile=verify_v32):
    for test in GROUPS:
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
