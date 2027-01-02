# SPDX-License-Identifier: GPL-2.0-or-later
"""V1150. Compare an absent final word with a late word on the original clock."""
from pathlib import Path
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE

from test_services import Replay
from test_startup_stage_peer_response import CALL, CTX, CURRENT, JOB
from test_startup_usb_recovery_compare import IDLE, recovery, semaphore, stamp, startup
from test_usb_replay import bundle, v, verify_v33


def delayed(r, point, gap):
    # The late profile supplies a miss at +100 and a new word at +330.
    # Extend the original 230 ms gap with every intervening clock interrupt.
    origin = 44900
    shift = gap-230
    v.require(shift >= 0 and shift % 10 == 0, "whole clock ticks")
    pulse = recovery.pulse
    history, counts = [], []

    def observe(cpu, pc, *_):
        history.append((pc, r.load(CTX+28), (r.load(recovery.CLOCK), r.load(recovery.CLOCK+4))))

    def ticks(machine, ms, *args, **kwargs):
        if ms == origin+110:
            for pc in (0x80007f88, 0x800088ca, CALL-1, recovery.BUILDER, recovery.RESUME):
                machine.cpu.hook_add(UC_HOOK_CODE, observe, begin=pc, end=pc)
        if ms != origin+330:
            pulse(machine, ms+(shift if ms > origin+330 else 0), *args, **kwargs)
            return
        sem = semaphore(machine, 2*machine.load(0x46b4))
        count = 0
        for offset in range(0, shift+1, 10):
            pulse(machine, ms+offset)
            recovery.blocked(machine, sem)
            recovery.check_usb(machine)
            v.require(machine.load(CURRENT) == IDLE and not history, "still waiting")
            count += 1
        counts.append(count)

    with patch.object(recovery, "pulse", ticks):
        result = startup(r, point, "late", 1)
    word = origin+100+gap
    v.require(counts == [shift//10+1] and result == "returned" and history == [
        (CALL-1, JOB, stamp(word)), (recovery.RESUME, 0, stamp(word+1110))],
        "one callback at the supplied word and only the later explicit resume")
    return result


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected V33 directory and ROM1 path")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for point, gap in zip(recovery.STAGES, (29990, 30000, 30010, 31240)):
        result = delayed(Replay(rom), point, gap)
        print("PASS: delayed", point, gap, result, "explicit only")
