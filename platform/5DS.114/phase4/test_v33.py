# SPDX-License-Identifier: GPL-2.0-or-later
"""V33. Exercise the current application on every inherited V32 group."""
from pathlib import Path
import sys

import test_manager_completion
import test_manager_passive
import test_manager_power
import test_manager_stock
import test_v32
import verify_v33

GROUPS = (test_manager_completion, test_manager_passive, test_manager_power,
          test_manager_stock, test_v32)


def main(out, rom, dest=None, *, profile=verify_v33):
    for test in GROUPS:
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
