# SPDX-License-Identifier: GPL-2.0-or-later
"""V177. Separate the provider output from the provider return value."""
from test_startup_usb_source_deferral import BEGIN, CONFIG, LOG, REQUEST, SAMPLE, prepare, select
from test_usb_replay import run, v

SLOT, PROVIDER = 0x9c60, 0xfe3d7400


def reader(r):
    prepare(r)
    r.code.extend([(SAMPLE, SAMPLE+4), (0xfe3d7422, 0xfe3d743e)])
    r.store(CONFIG+84, 0)
    r.store(SLOT, 0)


def exercise(r):
    reader(r)
    select(r, 1, 0, 0, 0, BEGIN)
    r.store(SLOT, PROVIDER+1)
    for value in (0, 1, 2):
        for reply in (0, 1, 2):
            def provide(dest, a, b):
                v.require(not r.load(dest), "empty sample")
                r.store(dest, value)
                return 1

            calls = [(PROVIDER, (None, 0, 0), provide)]
            if value == 1:
                calls.append((REQUEST, (1, 2), reply))
            deferred = value == reply == 1
            calls.append((LOG, (51, 1), 0) if deferred else BEGIN)
            select(r, 1, 0, 0, int(deferred), *calls)


if __name__ == "__main__":
    run("v177", exercise, [], "640 provider comparisons with 128 preparation deferrals")
