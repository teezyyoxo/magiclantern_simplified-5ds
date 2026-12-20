"""Replay the video property fixture using the shared ARM runner."""
from pathlib import Path
import sys

from run_fixture import replay


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
