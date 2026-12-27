# SPDX-License-Identifier: GPL-2.0-or-later
"""Check V22 and archived V14 through V21 replays, including every blank."""
from test_v21_suite import HELD, VISIBLE, main, report
import verify_v22

DARK = HELD | {"media-held", "abort-wake-held", "bridge-echo", "bridge-execute",
               "peer-normal-held", "peer-abort-held"}
SHOOT = VISIBLE | {"media-shoot", "media-exit", "abort-wake-shoot", "abort-wake-closed",
                   "peer-normal-shoot", "peer-normal-exit", "peer-abort-shoot", "peer-abort-closed"}


if __name__ == "__main__":
    root = main(profile=verify_v22, prior="v21", blank=DARK, shoot=SHOOT)
    report(root, held=DARK, total=141, dark=59)
