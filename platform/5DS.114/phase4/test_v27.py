# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V27. Verify the reply, receive and earlier shutdown controls."""
from pathlib import Path
import sys

import test_receiver
import test_receiver_batch
import test_receiver_reply
import test_v26
import verify_v27


def main(out, rom, dest=None, *, profile=verify_v27):
    for test in (test_receiver_reply, test_receiver_batch, test_receiver, test_v26):
        print("RUN", test.__name__, "on", profile.TAG, flush=True)
        test.main(out, rom, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
