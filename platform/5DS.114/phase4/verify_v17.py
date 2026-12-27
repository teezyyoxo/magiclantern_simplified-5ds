"""Pinned deferred media application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v17"
PACKAGE = "5DS-114-v17-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout")
PINS = {
    "v17.bin": "8611c996846cc2dfb6944e8e0bce2fd8ebc8d69578e35dfa41fe21d93cc839a0",
    PACKAGE: "023cec0f1f68954ea8832503cb596e95af053c551d727a66d71d2f4f7a727809",
}
RECORD_HASH = "01ff8be12fc739aedee12d794cc84aca925680c2c27a82a158cee771f2060b6b"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
