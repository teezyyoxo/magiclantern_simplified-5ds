# SPDX-License-Identifier: GPL-2.0-or-later
"""V31. Keep the V30 registration replays and all inherited GUI controls."""
from pathlib import Path
import sys

import test_early_owner
import test_first_owner
import test_first_transfer
import test_inline_owner
import test_publication_limits
import test_restored_dispatch
import test_startup_stream
import test_v30
import verify_v31

GROUPS = (test_early_owner, test_first_owner, test_inline_owner, test_publication_limits,
          test_first_transfer, test_restored_dispatch, test_startup_stream, test_v30)


def main(out, rom, dest=None, *, profile=verify_v31):
    for test in GROUPS:
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
