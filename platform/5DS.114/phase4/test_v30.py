# SPDX-License-Identifier: GPL-2.0-or-later
"""V30. Retain all inherited cases that omit the early manager or dispatch directly."""
from pathlib import Path
import sys

import test_bound_abort
import test_owned_post
import test_owned_wait
import test_owner_limits
import test_ownership
import test_v29
import verify_v30


def main(out, rom, dest=None, *, profile=verify_v30):
    for test in (test_ownership, test_owned_post, test_owner_limits, test_bound_abort,
                 test_owned_wait, test_v29):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
