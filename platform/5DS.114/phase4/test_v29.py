# SPDX-License-Identifier: GPL-2.0-or-later
"""V29. Preserve all V28 controls, including schedules before subscriber binding."""
from pathlib import Path
import sys

import test_peer_link
import test_peer_reply
import test_peer_words
import test_v28
import verify_v29


def main(out, rom, dest=None, *, profile=verify_v29):
    for test in (test_peer_link, test_peer_reply, test_peer_words, test_v28):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
