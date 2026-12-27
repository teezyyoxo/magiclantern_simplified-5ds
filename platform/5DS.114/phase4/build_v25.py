"""Build the queued cancellation variant using the shared staged build."""
from pathlib import Path
import sys

import build_v10
import verify_v25

if __name__ == "__main__":
    build_v10.main(Path(sys.argv[1]).absolute(), Path(sys.argv[2]), verify_v25)
