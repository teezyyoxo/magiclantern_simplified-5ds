/* SPDX-License-Identifier: GPL-2.0-or-later
 * Synthetic controller and dialog storage for the ML accessors. */
#include "dryos.h"

struct gui_task_list gui_task_list;
struct dialog *volatile LiveViewApp_dialog;
static struct gui_task task;
static struct dialog d;
static struct window window;

#define CHECK(cond) do { if (!(cond)) return __LINE__; } while (0)
_Static_assert(sizeof(struct event) == 16, "GUI event size");
_Static_assert(__builtin_offsetof(struct event, param) == 4, "button code");
_Static_assert(__builtin_offsetof(struct event, obj) == 8, "event object");
_Static_assert(__builtin_offsetof(struct event, arg) == 12, "event argument");
_Static_assert(__builtin_offsetof(struct gui_task, priv) == 4, "private data");
_Static_assert(__builtin_offsetof(struct gui_task, signature) == 12, "controller signature");

int test_gui(void)
{
    CHECK(!get_current_dialog_handler() && !get_liveview_dialog());
    gui_task_list.current = (struct gui_task *)5;
    LiveViewApp_dialog = (struct dialog *)5;
    CHECK(!get_current_dialog_handler() && !get_liveview_dialog());

    gui_task_list.current = &task;
    task.priv = (void *)0x2000;  /* Unmapped non-dialog private data. */
    task.signature = (const char *)WINSYS_CONTROLLER_SIGNATURE;
    CHECK(!get_current_dialog_handler());
    task.handler = (gui_event_handler)WINSYS_DIALOG_CONTROLLER;
    task.priv = &d;
    d.handler = (void *)0xfe4250cf;
    CHECK(!get_current_dialog_handler());
    d.type = (char *)WINSYS_DIALOG_SIGNATURE;
    CHECK(!get_current_dialog_handler());
    d.controller = &task;
    CHECK(get_current_dialog_handler() == d.handler);
    task.signature = NULL;
    CHECK(!get_current_dialog_handler());

    LiveViewApp_dialog = &d;
    d.window = &window;
    window.type = (const char *)WINSYS_WINDOW_SIGNATURE;
    CHECK(!get_liveview_dialog());  /* Still the playback handler. */
    d.handler = (void *)WINSYS_LIVEVIEW_HANDLER;
    CHECK(get_liveview_dialog() == &d);
    window.type = NULL;
    CHECK(!get_liveview_dialog());
    d.window = NULL;
    CHECK(!get_liveview_dialog());
    return 0;
}
