# SPDX-License-Identifier: GPL-2.0-or-later
"""V73. Separate Ceres job submission from completion and channel delivery.

All external operations stop at synthetic service boundaries. No transport,
camera, card or wall clock participates.
"""
from itertools import product

from test_services import Replay, STACK
from test_startup_usb_record_owners import ALLOC, BASE, CLEAR, FREE, allocate, bind, clear, setup
from test_usb_direct_listener import ENTRY, FIND, LISTENER, LOG, MESSAGE, REGISTER, SLEEP
from test_usb_replay import run, v

CLIENT, HEAD, JOB, SECOND, TEMP = (BASE+i for i in (2048, 2088, 3072, 3328, 3584))
STATE, HANDLE, REQUEST = 0xa084, 0xa048, 31
QUEUE, COMPLETE = 0xfe19434f, 0xfe194c3b
GIVE = 0xfe3f4480
REGIONS = [(0xfe193e98, 0xfe193ef2), (0xfe19434e, 0xfe1943a2), (0xfe19445c, 0xfe194460),
           (0xfe194a76, 0xfe194a9a), (0xfe194b74, 0xfe194b76), (0xfe194bea, 0xfe194c02),
           (0xfe190bfe, 0xfe190c10), (0xfe1908c0, 0xfe190924), (COMPLETE-1, 0xfe194c88),
           (0xfe195092, 0xfe19509e), (0xfe19504c, 0xfe19504e), (0xfe195144, 0xfe195146),
           (0xfe195170, 0xfe195172), (0xfe19529e, 0xfe1952b4), (0xfe1952e6, 0xfe1952f0),
           (0xfe195314, 0xfe195326), (0xfe195120, 0xfe195126), (ENTRY, ENTRY+4),
           (FIND, 0xfe41807c), (0xfe418b06, 0xfe418b54), (LISTENER, 0xfe416ae0),
           (0xfe416bb0, 0xfe416d16)]


def request(r):
    # Check only the callback decision after the supplied response service.
    # The callback target is read from the operation registration literal.
    receiver = r.load(0xfe140124)
    v.require(receiver == 0xfe193e99, "registered operation receiver")
    r.store(HANDLE, 0xfe417483)
    r.store(HANDLE+4, CLIENT)
    r.store(STACK+4, 0)
    for result in (0, 1, 2, 3):
        if result & 1:
            tail = [(0xfe192e1a, (), 0), (LOG, (54, 6), 0)]
        else:
            tail = [(0xfe417482, (CLIENT, REQUEST, STACK-88), 0)]
        Replay.call(r, receiver, (0, 39, 0, 0, 0), 1 if result & 1 else result,
                    (CLEAR, (STACK-56, 36), clear(r)), (0xfe40d8bc, (39, STACK-56), result),
                    *tail)


def queue(r, job, ready, override, result):
    def copy(dest, src, length):
        r.cpu.mem_write(dest, bytes(r.cpu.mem_read(src, length)))
        return dest

    def post(event, payload, length):
        v.require(r.load(payload) == job and r.load(payload+4) == 49, "event payload")
        return result

    r.store(job+12, REQUEST)
    r.store(job+16, 48)
    r.store(CLIENT+864, override)
    calls = [(0xfe3f4488, (46,), ready), (LOG, (42, 3, None, job if ready or override else REQUEST), 0)]
    if ready or override:
        if result is None:
            calls.extend([(ALLOC, (8,), 0), (LOG, (42, 6, None, 5), 0)])
        else:
            calls.extend([(ALLOC, (8,), TEMP), (CLEAR, (TEMP, 8), clear(r)),
                          (0xfe3f4528, (TEMP+4, None, 4), copy),
                          (0xfe2885b0, (0xc1f2, TEMP, 8), post), (FREE, (TEMP,), 0)])
    else:
        calls.append((GIVE, (48,), 0))
    Replay.call(r, QUEUE, (CLIENT, job), 46, *calls)


def check_list(r, *jobs):
    links = [HEAD, *(j+4 for j in jobs)]
    for i, link in enumerate(links):
        v.require(r.load(link) == links[(i+1) % len(links)] and r.load(link+4) == links[i-1],
                  "both job links")


def complete(r, job, deliver):
    calls = [(CLEAR, (STACK-180, 152), clear(r)), (LOG, (42, 3), 0)]
    if r.load(job+12) != REQUEST:
        calls.append((GIVE, (48,), 0))
    elif deliver:
        for value, message in ((0, 2), (1, 1)):
            if value:
                calls.append((SLEEP, (1000,), 0))
            calls.append((LOG, (51, 1, None, value), 0))
            for channel in (1, 0):
                calls.append((MESSAGE, (message, 0, channel), 0))
    Replay.call(r, COMPLETE, (CLIENT, job, 0), 46, *calls)
    v.require(not r.load(job+4) and not r.load(job+8), "completed job unlinked")


def exercise(r):
    setup(r, (0x4000, 0xa000))
    r.code.extend(REGIONS)
    for table, method in ((0xfe9f84e4, QUEUE), (0xfe9f84f4, COMPLETE)):
        v.require(r.load(table) == method == r.load(table+8), "Ceres methods")
    request(r)
    Replay.call(r, REGISTER | 1, (LISTENER+1,), LISTENER+1)
    r.store(STATE, 46)
    r.store(CLIENT+12, 42)
    r.store(CLIENT+56, 49)
    r.store(HEAD, HEAD)
    r.store(HEAD+4, HEAD)
    for i in range(10):
        allocate(r, i)
    for match in (False, True):
        if match:
            bind(r, 9, 16, {16: 9})
        queue(r, JOB, 0, 0, 0)
        check_list(r)
        for ready, override, result in product((0, 1), (0, 4096), (None, 0, 1)):
            if not ready and not override:
                continue
            queue(r, JOB, ready, override, result)
            check_list(r, JOB)
            # Explicitly supply completion even for failure controls. No time
            # advance, return code or queued job is treated as a reply.
            complete(r, JOB, match)
            check_list(r)
        for first, last in ((JOB, SECOND), (SECOND, JOB)):
            queue(r, JOB, 1, 0, 0)
            queue(r, SECOND, 1, 0, 0)
            check_list(r, SECOND, JOB)
            complete(r, first, match)
            check_list(r, last)
            complete(r, last, match)
            check_list(r)
        queue(r, JOB, 1, 0, 0)
        r.store(JOB+12, 30)  # Compare only the completion decision with a neighboring tag.
        complete(r, JOB, False)
        check_list(r)


if __name__ == "__main__":
    run("v73", exercise, [], "1792 supplied completions, 832 sleep requests, 3328 manager posts")
