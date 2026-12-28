# SPDX-License-Identifier: GPL-2.0-or-later
"""V33. Follow a GUI shutdown message from the serial input to the idle controller."""
from itertools import product
from pathlib import Path
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

from test_cancel_controller import BEGIN, FREE, INFO, WIN, power_state
import test_gui_kernel as kernel
import test_v10
from test_manager_stock import (Boot, EXECUTE, FLAGS, GUI, QUEUE, REQUEST, Regular,
                                STOP_EVENT, bundle, neutral, snapshot, stock, v)
from test_ownership import LOG
from test_peer_reply import PeerWait
from test_registration_order import MACHINE, TABLE
from test_sender_defaults import HANDLERS, PM, SHUTDOWN, words
import verify_v33

CTRL, SEM, POOL, EVENTS = 0xa3bc, 0x10d000, 0x10d100, 0x10d300
EMPTY, OTHER = 0x10d500, 0x10d600
PROP, OBJ, CALLBACK = 0x1000014e, 0x1c314, 0xfe0f2b43
POLL, DEPTH, POST = kernel.POLL, 0xfe3f42e8, kernel.POST
SET, WAIT, CHECK, CLEAR = 0xfe3f44a8, 0xfe3f43d0, 0xfe3f42a8, 0xfe3f43c8


class Waiting(Exception):
    """Stop when the consumer attempts its next empty wait."""


class QueuePath:
    ten_first, other_first, event_kind = True, True, 14
    via_table = False
    point = "no-mask"
    drain = PeerWait.drain
    link_ready = PeerWait.link_ready

    def __init__(self, *args):
        self.seen = []
        self.routed = []
        super().__init__(*args)
        self.is_abort = False

    def call(self, name, args, expected, *steps, **opts):
        # The isolated sender fixture uses manager 0. The stock constructor creates 1.
        if args[:1] == (PM,) and name in (self.load(HANDLERS+40), self.load(HANDLERS+80)):
            v.require(self.load(PM+12) == 1, "wrong manager id")
            steps = tuple((LOG, (1, *params[1:]), result)
                          if pc == LOG and len(params) == 4 and params[0] == 0 else
                          (pc, params, result) for pc, params, result in steps)
        if self.via_table and args[:1] == (PM,):
            for kind, size in ((10, 20), (5, None), (6, 16)):
                if name == self.load(HANDLERS+kind*8):
                    v.require(self.load(MACHINE+16) == TABLE and self.published, "stock table required")
                    self.routed.append(kind)
                    args = (MACHINE, PM, kind, args[1], size if size else args[2])
                    name, expected = 0x2339, MACHINE
                    break
        return super().call(name, args, expected, *steps, **opts)

    def open_controller(self, position, registered):
        self.k, self.q_ctrl = kernel.queue(self.source, position)
        self.k.store(self.q_ctrl+16, 512)
        self.position = position
        self.msg = self.load(0xfe513824)
        v.require(self.msg == 0x30ae0 and self.load(0xfe513260) == CTRL, "controller pool")
        self.code += [(0xfe5135a2, 0xfe513618), (0xfe513238, 0xfe513260),
                      (0xfe513354, 0xfe51342a), (0xfe512edc, 0xfe513128),
                      (0xfe513676, 0xfe51369c), (0xfe512eb4, 0xfe512ebc),
                      (0xfe13f578, 0xfe13f5a6), (0xfe48688c, 0xfe486960),
                      (0xfe4882b4, 0xfe4882c4), (0xfe487f6e, 0xfe487f70)]
        create = 0xfe3f4470
        self.call(0xfe5135c7, (), None,
                  (create, (None, 512), kernel.HANDLE), (create, (None, 512), POOL),
                  (0xfe3f43f8, (None, 1), SEM), (create, (None, 30), OTHER),
                  (create, (None, 30), EMPTY), (0xfe3f4368, (0, 0), EVENTS))
        v.require(self.load(CTRL+36) == 0xfe512eb5, "default filter")
        if registered:
            for n, entry in enumerate((0xfe5135a3, 0xfe5135af, 0xfe5135bb)):
                fn = self.load(0xfe13fa14+4*n)
                self.call(entry, (fn,), None)
                v.require(self.load(CTRL+36+4*n) == fn, "filter setter")
            v.require(self.load(CTRL+36) == 0xfe13f579, "active filter")
        self.forwarded = []
        self.returned = []

    def queued_count(self):
        return self.k.load(self.q_ctrl+16) >> 16

    def depth_call(self, handle, dst):
        self.store(dst, {kernel.HANDLE: self.queued_count(), EMPTY: 30, OTHER: 0}[handle])
        return 0

    def forward(self, ptr, number=None):
        if self.returned:
            v.require(self.returned == [self.msg] and not self.queued_count(), "record still pending")
            self.position = (self.position+1) % 512
            self.returned.clear()
            self.forwarded.clear()
        depth = self.load(GUI+12)

        def receive(q, dst, timeout):
            self.store(dst, ptr)
            return 0

        def allocate(pool, dst):
            self.store(dst, self.msg)
            return 0

        def send(handle, record):
            self.delivered = tuple(self.load(record+i) for i in (0, 4, 8))
            v.require(self.delivered[:2] == (PROP, 0), "stop property")
            obj = self.delivered[2]
            if number is None:
                v.require(obj == OBJ and self.cpu.mem_read(obj, 12) == words(CALLBACK, 0x8000, 1),
                          "stock stop object")
            else:
                v.require(self.base+20 <= obj < self.base+20+32*12 and
                          (obj-self.base-20) % 12 == 0 and
                          self.cpu.mem_read(obj, 12) == words(self.s["stop_reply"], number, 1),
                          "tracked stop object")
                self.messages[number] = self.delivered
            self.k.call(POST, (handle, record), 0)
            return 0

        release = [(FREE, (WIN,), 0)] if number and not self.releases else []
        calls = [
            (STOP_EVENT, (QUEUE, None, 0), receive), *release, (LOG, (0x84, 1), 0),
            (0xfe2bd754, (1,), 0), (0xfe3f44e0, (SEM, 0), 0),
            (POLL, (POOL, None), allocate), (POST, (kernel.HANDLE, self.msg), send),
            (DEPTH, (kernel.HANDLE, None), self.depth_call), (SET, (EVENTS, 1), 0),
            (0xfe3f4480, (SEM,), 0), (0xfe2bd754, (0,), 0)]
        self.run_gui(self.allocator(calls) if number else calls)
        v.require(self.queued_count() == 1 and self.load(GUI+12) == depth-1 and not self.fifo,
                  "controller enqueue or early callback")

    def run_gui(self, calls):
        self.drive(None, STOP_EVENT, calls)

    def dispatch_controller(self, services):
        def poll(handle, dst):
            if not self.queued_count():
                return 1
            msg = kernel.read(self.k, POLL)
            v.require(msg == self.msg, "wrong controller record")
            self.store(dst, msg)
            return 0

        def route(cpu, pc, size, unused):
            args = tuple(cpu.reg_read(reg) for reg in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2))
            self.forwarded.append(args)
            v.require(args == self.delivered and self.cpu.mem_read(CTRL+48, 12) == words(*args),
                      "controller changed arguments")

        def put(pool, msg):
            self.returned.append(msg)
            return 0

        def wait(*args):
            raise Waiting

        # Execute the classifier in both the filter and the downstream controller.
        v.require(services[1] == (0xfe48688c, (PROP,), 0), "classifier changed")
        del services[1]

        def depth(q):
            return DEPTH, (q, None), self.depth_call

        receive = (POLL, (kernel.HANDLE, None), poll)
        calls = [depth(kernel.HANDLE), (SET, (EVENTS, 1), 0), depth(OTHER),
                 (WAIT, (EVENTS, 7, 0), 0), (CHECK, (EVENTS, 2, None), 1),
                 (CHECK, (EVENTS, 1, None), 0), depth(EMPTY), receive]
        if self.load(CTRL+36) == 0xfe512eb5:
            calls += [(0xfe3f4440, (), 0), (0xfe3f4448, (), 0), depth(kernel.HANDLE)]
        calls += [(0xfe46d846, (CTRL+12,), 0), *services, depth(kernel.HANDLE),
                  (POST, (POOL, self.msg), put), depth(EMPTY), receive,
                  (CLEAR, (EVENTS, 1), 0), (0xfe3f42a0, (EVENTS, 4, None), 1),
                  depth(kernel.HANDLE), depth(OTHER), (WAIT, (EVENTS, 7, 0), wait)]
        hook = self.cpu.hook_add(UC_HOOK_CODE, route, begin=0xfe61b1a2, end=0xfe61b1a2)
        saved = self.code
        self.code = [(a, b) for a, b in saved if a not in (WAIT, CLEAR)]
        try:
            self.call(0xfe512edd, (), None, *calls)
        except Waiting:
            v.require(self.returned == [self.msg] and self.forwarded == [self.delivered] and
                      self.k.load(self.q_ctrl+24) == ((self.position+1) % 512)*0x10001 and
                      not self.queued_count(), "controller did not retire one record")
        else:
            raise AssertionError("consumer exited")
        finally:
            self.code = saved
            self.cpu.hook_del(hook)


class Untracked(QueuePath, Regular):
    def start_stop(self, position=511, registered=True):
        self.install()
        Boot.start(self, test_v10.BACKGROUND)
        receive, handlers = Boot.event(self, 0, 8)
        self.drive(None, STOP_EVENT, [receive, *handlers])
        self.check_stock()
        self.enqueue_stop()
        self.check_event()
        self.first = self.event_ptr
        self.open_controller(position, registered)

    def check_path(self, case, flag):
        # No clock or peer reply after the last supplied input.
        first = self.trailer
        if case != "gui":
            self.forward(self.first)
        if case == "repeat":
            self.trailer = flag
            self.input(0, [BEGIN, INFO], first)
            v.require(self.event_ptr == self.first and power_state(self) == (REQUEST, 0, 0, 1)
                      and self.load(REQUEST+32) == 0x8000, "duplicate changed request")
        if case in ("canceled", "gui", "controller"):
            self.begin_cancel(flag, False)
        replace = case in ("gui", "controller")
        if replace:
            self.reissue_normal(EXECUTE, first, 0)
        if case == "gui":
            self.forward(self.first)
        owner = EXECUTE if replace else 0 if case == "canceled" else REQUEST
        v.require(self.queued_count() == 1 and self.load(GUI+12) == int(replace) and
                  not self.fifo and (not owner or self.load(owner+32) == 0x8000),
                  "unexpected state before dispatch")
        self.complete_first(owner)
        inputs = [0, 4, 0] if replace else {"repeat": [0, 0], "canceled": [0, 4]}.get(case, [0])
        v.require([p[0] for p in self.posts] == inputs and self.serial_frames == len(inputs) and
                  self.forwarded == [(PROP, 0, OBJ)] and self.load(GUI+12) == int(replace) and
                  not self.handoffs and not self.writes and not self.queued and
                  self.ring() == self.frozen, "unexpected traffic")
        ack = case in ("canceled", "gui", "controller") and flag and not first
        self.check_tx([bytes((6, 0, 0, 2, 11, 0))] if ack else [], gui_depth=int(replace))
        v.require(self.notifications == ([0xc0003] if ack else []), "unexpected signal")
        if owner:
            v.require(not self.load(owner+32) and list(self.fifo) == [0], "stage not queued")
        else:
            v.require(not self.returned and not self.fifo, "passed ownerless callback boundary")


CASES = ("single", "repeat", "canceled", "gui", "controller")


def main(out, rom, dest=None, *, profile=verify_v33):
    if dest:
        neutral()
    data = bundle(out, rom, profile)
    packets = stock(data[0])
    for case, thumb, position, registered, first in product(CASES, FLAGS, (0, 511), FLAGS, FLAGS):
        for flag in ((False,) if case == "single" else FLAGS):
            if dest and (thumb or not position or not registered or first or flag):
                continue
            r = Untracked(data, packets, thumb, int(first), True)
            r.start_stop(position, registered)
            r.check_path(case, int(flag))
            if dest:
                snapshot(r, test_v10.BACKGROUND, dest, "controller-"+case, profile.TAG)
            print("OBSERVED: CtrlSrv", case, thumb, position, registered, first, flag,
                  "GUI left", r.load(GUI+12), "stages", list(r.fifo))
    print("LIMIT: synthetic peer, scheduling, masks, services and controller state.")
    print("LIMIT: canceled stops at callback entry. A stage post does not prove shutdown.")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
