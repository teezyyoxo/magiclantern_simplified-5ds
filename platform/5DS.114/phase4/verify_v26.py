"""Pinned power delivery application and executable replay record."""
from pathlib import Path
import sys

import verify_v10 as shared

TAG = "v26"
PACKAGE = "5DS-114-v26-static-menu.BIN"
OUTPUTS = {src: name.replace("v10", TAG) for src, name in shared.OUTPUTS.items()}
EXTRA = shared.EXTRA + ("underlay", "stage_window", "gui_wait", "owner", "backlog", "used", "stop_pending",
                        "wait_count", "previous_message", "watch", "media_hold", "v17_gui_timeout", "deferred")
PINS = {
    "v26.bin": "a2ed9ee277c82beaf5637616a352a5f26ee42ffba5b42daa257526fad8522762",
    PACKAGE: "c86daf16095b0b7f2b3bfb49b96049e629654d67532d1f93c79dfee9844cc79a",
}
RECORD_HASH = "299ede69783bd7f2c49b37360b3f0eb8cababa189477ebddf43b7917166d4f45"

if __name__ == "__main__":
    shared.verify(Path(sys.argv[1]), Path(sys.argv[2]), profile=sys.modules[__name__])
