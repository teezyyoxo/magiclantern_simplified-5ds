# SPDX-License-Identifier: GPL-2.0-or-later
"""5DS.114 V19. Run service-order tests and replay the prior cases on V19."""
from pathlib import Path
import sys

import test_early_shutdown
import test_first_display
import test_power_registration
import test_registered_shutdown
import test_service_setup
import test_startup_services
import test_unavailable_services
import test_v18
import verify_v19 as profile


def main(out, rom_path, dest=None):
    if not dest:
        # These cases stop before a GUI surface exists.
        print("RUN test_unavailable_services", flush=True)
        test_unavailable_services.main(out, rom_path)
    for test in (test_service_setup, test_startup_services, test_power_registration,
                 test_registered_shutdown):
        print("RUN", test.__name__, flush=True)
        test.main(out, rom_path, dest)
    for test in (test_first_display, test_early_shutdown, test_v18):
        print("RUN", test.__name__, "on V19", flush=True)
        test.main(out, rom_path, dest, profile=profile)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
