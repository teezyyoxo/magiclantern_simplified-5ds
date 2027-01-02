# SPDX-License-Identifier: GPL-2.0-or-later
"""V1281–1290. Follow register 29 through the channel queue and callback."""
from pathlib import Path
import sys
from unittest.mock import patch

import test_startup_usb_gate_review as gate
import test_startup_usb_registered_irq as irq
from test_services import REGS, Replay
from test_startup_usb_ack_samples import GET, READ, SET, WORD, Transfers, idle, pair
from test_startup_usb_selector_switch import constructor, copy
from test_usb_replay import bundle, run, v, verify_v33

ROOT, CH2, CH1, EXTRA, ROWS = 0x370000, 0x371000, 0x371100, 0x371200, 0x32f34


def channels(r):
    r.cpu.mem_map(ROOT, 12288)
    if not any(a <= 0xd6b4 <= b for a, b, _ in r.cpu.mem_regions()):
        r.cpu.mem_map(0xd000, 4096)
    r.code.extend([(0xfe326d60, 0xfe326d7a), (0xfe326dd0, 0xfe326e3c),
                   (0xfe311268, 0xfe31128c), (0xfe326e3c, 0xfe326f0e), (0xfe311000, 0xfe311026),
                   (0xfe49d680, 0xfe49d6e0), (0xfe49df24, 0xfe49df9a),
                   (0xfe3114a4, 0xfe31150a), (0xfe49ecfa, 0xfe49edb0),
                   (0xfe49fe14, 0xfe49fe28)])
    services = (0xfe3f43f8, 0xfe3f4368, 0xfe3f43f0)
    r.code = [(a, b) for a, b in r.code if not any(a <= p < b for p in services)]
    steps = constructor(r)
    calls = [(0xfe3f4508, (0xcec,), ROOT), (0xfe3f4518, (ROOT, 0xcec), 0),
             (0xfe310e8e, (0xfe326d61, ROOT), 0)]
    for i, obj in enumerate((CH2, CH1)):
        calls.extend([(irq.LOG, (49, 1), 0), (irq.ALLOC, (92,), obj),
                      (0xfe3f44e8, (obj, 0xfea010c8, 92), copy(r)), (irq.LOG, (49, 1), 0),
                      (0xfe3f43f8, (None, 1), 100+2*i), (0xfe3f4368, (None, 0), 110+2*i)])
        if not i:
            calls.append((0xfe3f43f0, (0x8000,), 120))
    calls.extend([(irq.ALLOC, (2048,), ROOT+8192), (0xfe4df182, (None, None), 0)])
    return steps[:7]+calls+[(pc, tuple(ROOT if arg == 92 else arg for arg in args), res)
                            for pc, args, res in steps[8:]]


def trial(r, flags, late, size, when, mode=0):
    with patch.object(gate, "constructor", channels):
        _, packets = pair(r, 2, when)
    v.require([r.load(x) for x in (ROWS, ROWS+4, CH2+16, CH2+28, CH2+32)]
              == [CH1, CH2, 2, 0xfe326dd1, ROOT], "channel two registered")
    r.code.extend([(SET, GET+6), (0xfe49fdcc, 0xfe49fe14), (0xfe49ee7c, 0xfe49eee6),
                   (0xfe49f28c, 0xfe49f2ce), (0xfe49b51c, 0xfe49b548)])
    v.require(r.load(0xd6c0) == 64, "initial transfer limit")
    if mode:
        saved = r.cpu.context_save()
        Replay.call(r, 0xfe326d61, (ROOT, mode), None)
        r.cpu.context_restore(saved)
    limit = (64, 512, 1024)[mode]
    v.require(r.load(0xd6c0) == limit, "transfer limit")
    t = Transfers(r)
    t.begin(packets[0])
    t.reply(2)
    t.access(irq.SELECT+1, 0xfe49d476, READ, 29, 0, flags)
    pending = bool(flags & 8)
    calls = [(irq.LOG, (49, 1), 0), (irq.ALLOC, (12,), EXTRA)] if pending else []
    irq.until(r, 0xfe49d477, irq.NEXT, *calls)
    v.require(r.load(irq.QUEUE+16) == 10+((1+int(pending)) << 16), "queued after reply")
    if pending:
        v.require([r.load(EXTRA+i) for i in (0, 4, 8)] == [7, 0, CH2], "channel packet")
    t.begin(packets[1])
    t.reply(12, 5, 6)
    t.tail(irq.SELECT+1)
    v.require(r.load(WORD) == 0x60005, "second status stored")
    count, outcome = 0, 'idle'
    if pending:
        irq.until(r, irq.NEXT+1, 0xfe49ee7c, (irq.FREE, (EXTRA,), 0), (0xfe3f4500, (10,), 0))
        v.require(r.cpu.reg_read(REGS[0]) == CH2, "channel argument")
        t.access(0xfe49ee7d, 0xfe49ee9c, READ, 29, 0, late, (irq.LOG, (49, 1), 0))
        if not late & 8:
            irq.until(r, 0xfe49ee9d, irq.NEXT, (irq.LOG, (49, 3), 0))
        else:
            t.access(0xfe49ee9d, 0xfe49eeb4, irq.WRITE, 13, 0x103, 0)
            t.access(0xfe49eeb5, 0xfe49b540, READ, 13, 0, 0x9000)
            t.access(0xfe49b541, 0xfe49f2a2, READ, 14, 0, size)
            if size:
                irq.until(r, 0xfe49f2a3, 0xfe326dd0)
                count = min(1024, size)
                v.require([r.cpu.reg_read(k) for k in REGS[:2]] == [ROOT, count], "callback")
                if count > limit or count == 1024:
                    irq.until(r, 0xfe326dd1, 0xfe54d084)
                    line = 0x298 if count > limit else 0x2a6
                    v.require(r.cpu.reg_read(REGS[2]) == line, "diagnostic line")
                    outcome = f"diag-{line}"
                else:
                    irq.until(r, 0xfe326dd1, 0xfe49e674)
                    v.require([r.cpu.reg_read(k) for k in REGS[:3]]
                              == [CH2, ROOT+8, count], "receive arguments")
                    outcome = "receive"
            else:
                t.access(0xfe49f2a3, irq.NEXT, irq.WRITE, 13, 0, 0)
    if not count:
        idle(r)
    v.require(t.bus.interrupts == len(t.trace), "bus completions")
    return count, len(t.trace), outcome


if __name__ == "__main__":
    run("v1290", irq.exercise, [], "64 board limit controls before channel delivery")
    rom = bundle(Path(sys.argv[1]), Path(sys.argv[2]), verify_v33)[0]
    for flags in (0, 4, 8, 12):
        cases = [(0, 0, 0)]
        if flags & 8:
            cases.extend((8, size, mode) for mode, limit in enumerate((64, 512, 1024))
                         for size in (0, 1, limit-1, limit, limit+1))
        for late, size, mode in cases:
            for when in ("before", "after"):
                result = trial(Replay(rom), flags, late, size, when, mode)
                print("PASS: channel", flags, late, size, when, mode, *result)
