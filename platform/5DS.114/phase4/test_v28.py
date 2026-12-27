# SPDX-License-Identifier: GPL-2.0-or-later
"""V28. Retain the V27 sender controls and all earlier shutdown checks."""
from pathlib import Path
import sys

import test_sender_cancel
import test_sender_defaults
import test_sender_followup
import test_v27
import verify_v28


def main(out, rom, dest=None, *, profile=verify_v28):
    for test in (test_sender_defaults, test_sender_cancel, test_sender_followup, test_v27):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
