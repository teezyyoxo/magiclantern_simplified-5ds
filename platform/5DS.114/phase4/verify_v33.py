"""Pinned stock controller replay application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v33"
PACKAGE = "5DS-114-v33-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred",
                        "lifecycle", "observe_power", "stop_reply", "stage_one", "register_power",
                        "publish_power", "machine", "actions", "v30_ml_pre_init", "stop_records",
                        "manager_start")
PINS = {
    "v33.bin": "0681b7da674fb983a4ba9b00cfe34af71be2d3c1e07a6928565317b5b20b2d2e",
    PACKAGE: "d73c9e4c693f618badd8b225f933c443582bdd8636553a8a9678dde0eae67668",
}
RECORD_HASH = "496ca7dce43b4bf65ae0c22e4574ad7ba4d0874b218d31457d8d0402b2d4ea74"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
