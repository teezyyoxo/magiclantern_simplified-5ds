# SPDX-License-Identifier: GPL-2.0-or-later
"""Check V20, then require the saved V14 through V19 suites to pass."""
from test_v19_suite import BLANK, SHOOT, main
import verify_v20


if __name__ == "__main__":
    main(profile=verify_v20, prior="v19",
         blank=BLANK | {"busy-worker", "busy-inline", "cached-current", "cached-inactive"},
         shoot=SHOOT | {"timer-held", "timer-released"})
