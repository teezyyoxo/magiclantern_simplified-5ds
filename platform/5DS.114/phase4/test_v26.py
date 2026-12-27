# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V26. Replay cancellation and the paint controls on one build."""
from pathlib import Path
import sys

import test_active_redraw
import test_cancel_controller
import test_cancel_paint
import test_manager_order
import test_v24
import verify_v26


def main(out, rom, dest=None, *, profile=verify_v26):
    for test in (test_cancel_controller, test_manager_order, test_cancel_paint, test_active_redraw, test_v24):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
