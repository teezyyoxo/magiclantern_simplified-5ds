# SPDX-License-Identifier: GPL-2.0-or-later
"""V70. Compare the direct channel listener with the two queued property routes."""
from pathlib import Path
import sys

from test_services import REGS, Replay
from test_startup_usb_channels import CHANNEL, LISTENER, bundle, v, verify_v33
from test_startup_usb_session import MESSAGE

TABLE, RECORDS = 0x20aec, 0x102000
FIND, ENTRY = 0xfe418060, 0xfe41747e
REGISTER, SLOT = 0xfe418b4e, 0x4fc0
LOG, SLEEP = 0xfe3f4530, 0xfe3f4500


class Listener(Replay):
    def step(self, cpu, pc, size, data):
        if pc == LISTENER:
            record = cpu.reg_read(REGS[0])
            self.records.append((self.load(record), self.load(record+4), self.load(self.load(record+8))))
        super().step(cpu, pc, size, data)


def main(out, rom):
    r = Listener(bundle(out, rom, verify_v33)[0])
    r.cpu.mem_map(0x4000, 4096)
    r.cpu.mem_map(0x20000, 4096)
    r.code = [(ENTRY, ENTRY+4), (FIND, 0xfe41807c), (0xfe418b06, 0xfe418b54),
              (LISTENER, 0xfe416ae0), (0xfe416bb0, 0xfe416d16)]
    r.call(REGISTER | 1, (LISTENER+1,), LISTENER+1)
    v.require(r.load(SLOT) == LISTENER+1, "listener pointer")
    for matches in ((), *((i,) for i in range(10)), (2, 7)):
        for i in range(10):
            record = RECORDS+i*32
            r.store(TABLE+4*i, record)
            r.store(record+4, 0x14 if i in matches else 4)
        r.call(FIND | 1, (16,), RECORDS+32*matches[0] if matches else 0)
        # Stop at the manager post service. The sleep records its duration.
        calls = []
        if matches:
            for value, message in ((0, 2), (1, 1)):
                if value:
                    calls.append((SLEEP, (1000,), 0))
                calls.append((LOG, (0x33, 1, None, value), 0))
                for channel in (1, 0):
                    calls.append((MESSAGE, (message, 0, channel), 0))
        r.records = []
        r.call(ENTRY | 1, (0, 0), 0, *calls)
        expected = [(CHANNEL, 4, 0), (CHANNEL, 4, 1)] if matches else []
        v.require(r.records == expected, "channel property delivery")
    print("PASS: 12 table configurations, 11 sleep requests and 44 ordered manager posts")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
