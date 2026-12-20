"""Exercise the ordinary 5DS menu tasks on the private ML canvas."""
from test_callbacks import Callbacks
from test_delivery import Events, GUI, TERMINATE, word
from test_display import install_fonts
from test_tasks import MENU, QUEUES
from test_worker import context, inputs, v

UI = "menu_task"


class Menu(Events):
    def start(self, data):
        self.subscribe(data)
        install_fonts(data, self)
        self.tick()
        for name in (UI, MENU):
            self.advance(name)
            self.check_wait(name, 500)
        v.require(not self.shown() and not self.held and not self.pending_words,
                  "initial menu state")

    def respond(self, pc, a, b, c, d):
        # debug_menu_init registers entries on the menu task's first turn.
        if self.active and self.active.name == UI and pc in (self.s["__mem_malloc"], self.s["memset"]):
            v.require(not self.locked and not self.batch[UI].saved, "late menu allocation")
            if pc == self.s["memset"]:
                v.require((a, c) == self.allocations[-1], "menu allocation clear")
            return Callbacks.respond(self, pc, a, b, c, d)
        return super().respond(pc, a, b, c, d)

    def shown(self):
        return self.invoke("gui_menu_shown")


def check_pending(data):
    r = context(*data, replay_type=Menu)
    r.start(data)
    r.invoke("menu_redraw")
    r.send(GUI, word(0))
    v.require(r.posts == [(QUEUES[MENU], False)], "property delivery lost queue history")
    r.advance(MENU)
    v.require(not r.pending_words and not r.owns, "closed menu drew")
    r.invoke("gui_open_menu")
    v.require(r.signals[r.batch[UI].wait[1]] == 1 and not r.shown(), "menu wakeup")
    r.send(TERMINATE, word(0))
    for name in (UI, MENU):
        r.advance(name)
        v.require(r.batch[name].exited, "menu survived shutdown")
    v.require(not r.shown() and not r.pending_words, "cancelled entry ran")
    print("PASS: closed menu, independent queue history and shutdown before entry")


if __name__ == "__main__":
    check_pending(inputs())
