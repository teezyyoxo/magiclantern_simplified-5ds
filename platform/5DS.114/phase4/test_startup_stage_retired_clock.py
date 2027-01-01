# SPDX-License-Identifier: GPL-2.0-or-later
"""V1000. Hold the explicit resume control for ten more seconds of timer interrupts."""
from pathlib import Path
import sys
from unittest.mock import patch

import test_startup_stage_fifth_recovery as recovery
from test_startup_reboot_clock import timestamp
from test_startup_stage_fifth_recovery import (CLOCK, CURRENT, STAGES, USB, Replay, blocked, bulk,
                                               check_usb, control, pulse, stalled)
from test_startup_usb_ipc_vector import semaphore
from test_usb_replay import bundle, v, verify_v33


def trial(r, stage="header", profile="late"):
    # Interpose only at the harness's explicit positive control. All original
    # event monitors remain installed throughout the additional interrupts.
    observed = []
    start = {"late": 45340, "missing": 45230, "ack": 45110}[profile]

    def extend(machine, active):
        v.require(machine is r and not active and r.load(CURRENT) == bulk.IDLE,
                  "idle before control")
        v.require(timestamp(r, CLOCK) == bulk.stamp(start), "initial time")
        for elapsed in range(10, 10001, 10):
            pulse(r, start+elapsed)
            check_usb(r)
            if profile != "ack":
                stalled(r, 0)
            if profile == "missing":
                blocked(r, semaphore(r, 2*r.load(0x46b4)))
            v.require(r.load(CURRENT) == bulk.IDLE and r.load(USB+24) == 0x20002
                      and r.load(bulk.QUEUE) == bulk.WORKER, "idle and worker wait")
            if elapsed in (100, 1000, 5000, 10000):
                observed.append(elapsed)
        control(r, active)

    with patch.object(recovery, "control", extend):
        result = recovery.trial(r, stage, profile)
    v.require(observed == [100, 1000, 5000, 10000] and
              result == ("peer" if profile == "missing" else "returned"),
              "complete observation and explicit control")
    return start+observed[-1]


if __name__ == "__main__":
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for stage in STAGES:
        for profile in ("late", "missing", "ack"):
            end = trial(Replay(rom), stage, profile)
            print("PASS: extended", stage, profile, 1000, end, "explicit only")
