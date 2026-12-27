# SPDX-License-Identifier: GPL-2.0-or-later
"""EOS 5DS 1.1.4. Empty property lists, owner replies and prior controls on V21."""
from pathlib import Path
import sys

import test_display_wake
import test_owner_reply
import test_power_inbox
import test_v20
import verify_v21 as profile


def main(out, rom_path, dest=None, *, profile=profile):
    for test in (test_display_wake, test_power_inbox, test_owner_reply):
        print("RUN", test.__name__, flush=True)
        test.main(out, rom_path, dest, profile=profile)
    test_v20.main(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
