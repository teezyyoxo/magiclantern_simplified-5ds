# SPDX-License-Identifier: GPL-2.0-or-later
"""V93. Place late matches on either side of the actual status retry limits."""
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ

from test_services import Replay
from test_startup_usb_access_budget import ACCESS, DRIVER, LEVEL, LOG, NATIVE, READ, STATUS, accesses
from test_startup_usb_flag_owners import BOTH, READY, REPLY
from test_startup_usb_setup_inputs import REGISTERED
from test_startup_usb_setup_poll import TABLE, prepare
from test_usb_replay import bundle, run, v, verify_v33


def setup_status(r):
    prepare(r)
    r.code.extend(NATIVE)
    r.store(TABLE+20, REGISTERED)
    r.store(REGISTERED, 1 << 16)


def sample(word):
    return [(ACCESS, (op, index-0x81, val), result) for op, index, val, result in accesses(word, 0)]


def exercise(r):
    setup_status(r)
    # Drop both lines at a successful ready read. A subsequent reply
    # arrives on a separate sample. Test one through four attempts.
    def drop(*args):
        r.store(REGISTERED, 0)
        r.store(LEVEL, 0)
        return READY

    for rejected in range(4):
        r.store(LEVEL, 1 << 16)
        r.store(REGISTERED, 1 << 16)
        r.store(DRIVER+28, 7)
        calls = sample(3)*rejected+sample(2)
        calls[0] = (ACCESS, (READ, 24, 0), drop)
        Replay.call(r, STATUS+1, (), 0, *calls, limit=5000)
        v.require(r.load(DRIVER+28) == 2 and not r.load(LEVEL), "valid after line drop")


def boundaries(rom):
    r = Replay(rom)
    setup_status(r)
    cpu = r.cpu
    cpu.hook_del(r.step_hook)
    for pc in (ACCESS, LOG):
        cpu.hook_add(UC_HOOK_CODE, r.step, begin=pc, end=pc)

    def observe(cpu, access, addr, size, value, data):
        if addr in (LEVEL, REGISTERED):
            pins.append(addr)

    cpu.hook_add(UC_HOOK_MEM_READ, observe, begin=LEVEL, end=REGISTERED+3)
    for retry in (False, True):
        for mask, at in ((READY, 0), (REPLY, 6)):
            bound = 100001 if retry and at else 10001
            for late in (False, True):
                for enabled in ((False, True) if late and at and not retry else (True,)):
                    pins = []
                    setup_status(r)
                    r.store(REGISTERED, int(enabled) << 16)
                    calls = sample(3)*int(retry)+sample(2)[:at]
                    calls.extend([(ACCESS, (READ, 24, 0), BOTH ^ mask)]*(bound-1+int(late)))
                    if not late:
                        calls.extend(sample(2)[at:])
                    elif not retry:
                        # The initial failure has a diagnostic read. Give
                        # it the matching bit to check the actual decision.
                        calls.append((ACCESS, (READ, 24, 0), mask))
                        if at:
                            calls.append((LOG, (0, 6 if enabled else 3), 0))
                    Replay.call(r, STATUS+1, (), int(late), *calls, limit=bound*20+5000)
                    expected = [LEVEL]+([REGISTERED] if late and at and not retry else [])
                    v.require(pins == expected and r.load(DRIVER+28) == (7 if late else 2)
                              and r.load(DRIVER) == int(not late), "flag boundary")
    print("PASS: nine full status boundaries including both reply diagnostic levels")


if __name__ == "__main__":
    run("v93", exercise, [], "256 line drops after entry")
    boundaries(bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0])
