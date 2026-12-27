# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V25. Replay cancellation and the paint controls on one build."""
from pathlib import Path
import sys

import test_active_redraw
import test_cancel_paint
import test_v24
import verify_v25


def main(out, rom, dest=None):
    for test in (test_cancel_paint, test_active_redraw, test_v24):
        print("RUN", test.__name__, "on v25", flush=True)
        test.main(out, rom, dest, profile=verify_v25)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
