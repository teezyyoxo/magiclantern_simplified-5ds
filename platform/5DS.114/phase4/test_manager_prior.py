# SPDX-License-Identifier: GPL-2.0-or-later
"""V32 comparison. Run forced startup conditions with the V31 application."""
from pathlib import Path
import sys

from test_manager_passive import main


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]), legacy=True)
