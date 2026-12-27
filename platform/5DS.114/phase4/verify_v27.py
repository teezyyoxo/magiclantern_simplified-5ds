"""Pinned sender state application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v27"
PACKAGE = "5DS-114-v27-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v27.bin": "0b4e0ebecce07bebc03c63586b162b917178278e14d43edea47fe7fdd2324d84",
    PACKAGE: "f36e831ff241cd6fe781f26939f950ad608996ef3715391e8411ba4fcb111cfc",
}
RECORD_HASH = "8c1faa38cea6e8271194998a896be335fbf0022f0a6f8daebe70538ad1c2db39"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
