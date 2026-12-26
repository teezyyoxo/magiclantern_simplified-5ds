"""Pinned deferred dispatch application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v15"
PACKAGE = "5DS-114-v15-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch")
PINS = {
    "v15.bin": "1d0622a16b8a40e9bed92f45180c30533c88528996294b56df44d49f16c08796",
    PACKAGE: "f34286a600b287d4aab0bbbced1332d3a776dd0410d6662599bfc50b265fcaa8",
}
RECORD_HASH = "36a435b3d093baf35b6f6de410bfbc7a70ccbf1bf73bfa31eacbca41385c21eb"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
