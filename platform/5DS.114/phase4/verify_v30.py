"""Pinned registration-time callback ownership application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v30"
PACKAGE = "5DS-114-v30-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred",
                        "lifecycle", "observe_power", "stop_reply", "stage_one", "register_power",
                        "publish_power", "machine", "actions", "v30_ml_pre_init")
PINS = {
    "v30.bin": "13e50cdbf96708ed52f1e86abc083c2743ab5df1484847a2e6040cd335674686",
    PACKAGE: "a30fd238544decac75d95ba693ab642cdd2e1df3fdba9e4d05be38cfa2be844d",
}
RECORD_HASH = "1d0f2b6324e08adf39d8fde9c1d6aa57ada24e030e9b1aae20e4314a525bfc18"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
