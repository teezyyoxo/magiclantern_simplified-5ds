"""Pinned manager startup application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v32"
PACKAGE = "5DS-114-v32-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred",
                        "lifecycle", "observe_power", "stop_reply", "stage_one", "register_power",
                        "publish_power", "machine", "actions", "v30_ml_pre_init", "stop_records",
                        "manager_start")
PINS = {
    "v32.bin": "5b9cc1f0cb6207c90dd97a221a5128155fe3985075e78a87f257a521612ce88c",
    PACKAGE: "f5d7a782e22760494baf300a9be83bdfcdd46a63aa70c519d7821ad3b2c6a023",
}
RECORD_HASH = "0f2303d33cd0035da14e10924313a19d7b79b1cfa03e96c1a2f3f41230c52c56"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
