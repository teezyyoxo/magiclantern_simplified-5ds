# SPDX-License-Identifier: GPL-2.0-or-later
"""V153. Feed the posted close into the running client with a command 27 signal."""
from test_startup_usb_client_gate import DECODE, LOOP, RECORD
from test_startup_usb_enable_next import NextWait, SECOND
from test_startup_usb_exchange import DRIVER, MSG, REGS
from test_startup_usb_stop_queue import DONE, QUEUE, StopWorker, exercise
from test_usb_replay import run, v


class Posted(StopWorker):
    def slice(self, start, end):
        super().slice(start, end)
        if self.consuming_client and end == LOOP and self.packet_index == 4:
            self.close_context = self.cpu.context_save()

    def client_stop(self):
        self.code.extend([(0xfe310d4e, 0xfe310d94), (0xfe49d782, 0xfe49d7cc),
                          (0xfe49df0c, 0xfe49df12)])
        self.resources[0xfe2d5348] = 0
        self.slice(LOOP+1, DECODE)
        self.slice(DECODE+1, 0xfe49d7b0)
        v.require(not self.load(DRIVER+8) and self.load(DONE+8) == 1
                  and self.load(MSG) == 23 and self.load(QUEUE+16) == 0x1000a,
                  "client posted stop before wait")
        self.stop_wait()

    def stop_wait(self):
        self.take_stop()
        self.run_stop()
        v.require(self.load(DONE+8) == 1, "one outstanding completion")
        self.tokens_left = 1

    def take_stop(self):
        self.slice(0xfe49d7b1, 0xfe49d7b4)
        v.require(self.client_waits == [(self.done, 10000, 1)]*3
                  and not self.cpu.reg_read(REGS[0]) and not self.load(DONE+8),
                  "stop wait returned")
        self.consuming_client = False

    def consume_pair(self):
        NextWait.consume_pair(self)
        saved = self.cpu.context_save()
        self.cpu.context_restore(self.close_context)
        self.consuming_client = True
        self.client_stop()
        v.require(self.packet_index == 5 and self.load(RECORD+32) == SECOND, "fifth packet")
        self.cpu.context_restore(saved)


if __name__ == "__main__":
    run("v153", exercise, [Posted], "4 posted closes took the command 27 signal before the stop worker ran")
