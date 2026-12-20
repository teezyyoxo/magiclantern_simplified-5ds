"""Exercise cancellation of the full linked 5DS task batch and late events."""
from test_delivery import ABORT, GUI, MODE, TERMINATE, TOKEN, word
from test_display import FRAME, TASK
from test_menu import Menu, UI
from test_tasks import MENU, SIGNALS, WAITS, check_gui
from test_worker import context, inputs, v


def shutdown(data, abort):
    r = context(*data, replay_type=Menu)
    r.start(data)
    for name in WAITS:
        if name not in (UI, MENU, TASK):
            r.advance(name)
    r.advance("focus_task")  # consume the initially available focus signal
    r.invoke("gui_open_menu")
    r.advance(UI)
    r.paint()
    r.tick()
    v.require(r.shown() and r.owns and r.load(r.frame) == FRAME, "active menu")
    published = (tuple(r.allocations), tuple(r.sems), r.locks, r.queues, r.registrations, r.tasks)
    v.require(tuple(map(len, published[:2])) == (25, 15) and published[2:] == (2, 2, 1, 15),
              "shared resource inventory")
    token = bytes(r.cpu.mem_read(TOKEN, 1224))
    # A second worker may neither replace the token nor create another batch.
    r.invoke("my_big_init_task", 0)
    r.invoke("gui_stop_menu")
    r.invoke("lens_focus_start", 1)
    r.invoke("NotifyBox", 100, 0x103000)
    r.produce()
    signals = [r.batch[name].wait[1] for name in SIGNALS]
    v.require(len(r.pending_words) == 2 and all(r.signals[h] for h in signals), "work pending")

    r.send(ABORT if abort else TERMINATE, word(int(abort)))
    v.require(r.invoke("magic_is_off") and not r.invoke("ml_tasks_running"), "admission open")
    posted = list(r.posts)
    for name in (reversed(WAITS) if abort else WAITS):
        r.advance(name)
        v.require(r.batch[name].exited, "blocked on shutdown " + name)
        # The Canon manager can still call back while peers are exiting.
        r.send(GUI, word(2), dispatch=False)
    r.send(MODE, word(3), dispatch=False)
    r.signal()
    r.produce()
    r.invoke("my_big_init_task", 0)
    v.require(not r.load(r.s["gui_state"]) and not r.load(r.s["shooting_mode"]) and
              not r.held and not r.locked and not r.depth and not r.capture_lock and
              not r.pending_words and not any(r.signals[h] for h in signals) and
              r.posts == posted and not r.power, "operation after shutdown")
    v.require(not r.shown() and not r.owns and not r.load(r.frame) and not r.load(r.valid)
              and not r.load(r.s["rgb_vram_info"]), "frame retention")
    v.require(published == (tuple(r.allocations), tuple(r.sems), r.locks, r.queues,
                            r.registrations, r.tasks) and not r.freed and
              r.cpu.mem_read(TOKEN, 1224) == token, "published storage reused")
    print("PASS: 15 exits, private frame freed, 16 late acknowledgements, boot resources retained",
          "abort" if abort else "shutdown")


if __name__ == "__main__":
    data = inputs()
    shutdown(data, False)
    shutdown(data, True)
    check_gui(data, stopped=True)
