# SPDX-License-Identifier: GPL-2.0-or-later
"""V75. Count the asynchronous waits inside a full 5DS.114 status sample."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC

from test_services import REGS, Replay
from test_startup_usb_status import ACCESS, DRIVER, NATIVE, PIN, READ, STATUS, WRITE
from test_usb_replay import run, v

BUS, BLOCK, LEVEL = 0x5b24, 0x385000, 0xd20b0028
WAKE, SUBMIT, REPLY = 0xfe3ddc38, 0xfe3de1d8, 0xfe3dd5d4
CREATE, TAKE, GIVE, DELETE = 0xfe3f43f8, 0xfe3f44e0, 0xfe3f4124, 0xfe3f44d8
GET, SPACE, POST, SET = 0xfe3f42e0, 0xfe3f42e8, 0xfe3f4490, 0xfe3f44a8
REPORT, LOG = 0xfe54d084, 0xfe3f4530
REGIONS = [*NATIVE, (PIN, PIN+14), (ACCESS, 0xfe4de334), (SUBMIT, 0xfe3de2a8),
           (REPLY, REPLY+8)]


def setup(r):
    for page in (0x5000, 0xa000, BLOCK, LEVEL & ~4095):
        if not any(lo <= page <= hi for lo, hi, _ in r.cpu.mem_regions()):
            r.cpu.mem_map(page, 4096)
    for offset, handle in ((24, 51), (28, 52), (32, 53), (48, 0)):
        r.store(BUS+offset, handle)
    r.store(DRIVER, 0)
    r.store(DRIVER+28, 7)
    r.store(DRIVER+68, 0)
    r.store(LEVEL, 1 << 16)
    r.code = REGIONS.copy()


def issue(r, handle, op, index, value):
    def reserve(pool, dest):
        r.store(dest, BLOCK)
        return 0

    def output(pool, dest):
        r.store(dest, 3)
        return 0

    def posted(queue, packet):
        context = r.load(packet+12)
        v.require([r.load(packet+i) for i in (0, 4, 8)] == [op, index | (value << 16), REPLY+1]
                  and r.load(context+4) == handle, "posted access and completion handle")
        return 0

    return [(CREATE, (None, 0), handle), (WAKE, (), 0), (GET, (53, None), reserve),
            (SPACE, (53, None), output), (POST, (52, BLOCK), posted), (SET, (51, 4), 0)]


def accesses(word, misses):
    for mask in (0x4000, 0x2000):
        for _ in range(misses):
            yield READ, 0x99, 0, mask ^ 0x6000
        yield READ, 0x99, 0, mask
        if mask == 0x4000:
            for index, value in ((0x99, mask), (0x90, 5), (0x91, 0), (0x92, 0), (0x93, 0)):
                yield WRITE, index, value, 0
        else:
            for index, value in enumerate((word & 65535, word >> 16, 11, 22), 0x9a):
                yield READ, index, 0, value
            yield WRITE, 0x99, mask, 0


def sample(r, words, misses):
    calls, waits = [], []
    transactions = [entry for word in words for entry in accesses(word, misses)]
    for i, (op, index, value, _) in enumerate(transactions):
        handle = 80+i
        calls.extend(issue(r, handle, op, index, value))
        calls.extend([(GIVE, (handle,), 0), (DELETE, (handle,), 0)])
    failed = int(words[-1] not in (1, 2))
    if failed:
        calls.append((LOG, (0, 1), 0))

    def reply(cpu, pc, size, data):
        # Deliver the callback at the wait boundary, then return a successful
        # take via the supplied give result. V75 counts calls, not kernel time.
        i = len(waits)
        v.require(cpu.reg_read(REGS[0]) == 80+i and cpu.reg_read(REGS[1]) == 5000, "inner wait")
        waits.append(5000)
        cpu.reg_write(REGS[0], transactions[i][3] | 0xbeef0000)
        cpu.reg_write(REGS[1], r.load(BLOCK+12))
        cpu.reg_write(UC_ARM_REG_PC, r.load(BLOCK+8))

    r.code.append((TAKE, TAKE+4))
    hook = r.cpu.hook_add(UC_HOOK_CODE, reply, begin=TAKE, end=TAKE)
    try:
        Replay.call(r, STATUS | 1, (), failed, *calls, limit=30000)
    finally:
        r.cpu.hook_del(hook)
        r.code.pop()
    expected = (0, 7) if failed else (int(words[-1] == 2), words[-1])
    v.require((r.load(DRIVER), r.load(DRIVER+28)) == expected
              and len(waits) == len(words)*(12+2*misses), "status and operation count")
    return len(waits)


def exercise(r):
    setup(r)
    for words, misses, count in (((2,), 0, 12), ((1,), 1, 14), ((0x10001, 2), 0, 24),
                                 ((0, 3, 0, 1), 0, 48), ((3, 3, 3, 3), 1, 56)):
        r.store(DRIVER, 0)
        r.store(DRIVER+28, 7)
        v.require(sample(r, words, misses) == count, "access budget")
    r.store(LEVEL, 0)
    Replay.call(r, STATUS | 1, (), 0)
    v.require(r.load(DRIVER+28) == 7, "disabled pin")
    # Stop the odd-return control at the diagnostic and supply a return
    # only to check what the access wrapper would do if execution continued.
    for result in (0, 2, 9):
        calls = issue(r, 80, READ, 0x99, 0)
        calls.append((TAKE, (80, 5000), result))
        if result & 1:
            calls.append((REPORT, (None, None, 0x451), 0))
        calls.append((DELETE, (80,), 0))
        Replay.call(r, ACCESS | 1, (READ, 24, 0), 0, *calls)


if __name__ == "__main__":
    run("v75", exercise, [], "9856 nested waits in 320 enabled samples and 192 return controls")
