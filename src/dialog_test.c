/** \file
 * Dialog test code
 * Based on http://code.google.com/p/400plus/source/browse/trunk/menu_developer.c
 */
#include "dryos.h"
#include "bmp.h"
#include "tasks.h"
#include "debug.h"
#include "menu.h"
#include "property.h"
#include "config.h"
#include "gui.h"
#include "lens.h"

#ifdef CONFIG_5DS_114
_Static_assert(__builtin_offsetof(struct gui_task_list, current) == 8, "current controller");
_Static_assert(__builtin_offsetof(struct dialog, controller) == 0x3c, "dialog controller");
_Static_assert(__builtin_offsetof(struct dialog, handler) == 0x64, "dialog callback");

/* Canon stores odd error codes in the same slots as object pointers.
 * These checks reject observed failure states. They do not pin lifetimes. */
static int is_dialog(const struct dialog *d)
{
    return d && !((uintptr_t)d & 3) && (uintptr_t)d->type == WINSYS_DIALOG_SIGNATURE;
}

struct dialog *get_liveview_dialog(void)
{
    extern struct dialog *volatile LiveViewApp_dialog;
    struct dialog *d = LiveViewApp_dialog;
    if (!is_dialog(d) || (uintptr_t)d->handler != WINSYS_LIVEVIEW_HANDLER ||
        !d->window || ((uintptr_t)d->window & 3) ||
        (uintptr_t)d->window->type != WINSYS_WINDOW_SIGNATURE)
        return NULL;
    return d;
}
#endif

void* get_current_dialog_handler()
{
    struct gui_task * current = gui_task_list.current;
#ifdef CONFIG_5DS_114
    /* Only dialog controllers carry a dialog as private data. */
    if (!current || ((uintptr_t)current & 3) ||
        (uintptr_t)current->signature != WINSYS_CONTROLLER_SIGNATURE ||
        (uintptr_t)current->handler != WINSYS_DIALOG_CONTROLLER)
        return NULL;
    struct dialog *d = current->priv;
    return is_dialog(d) && d->controller == current ? d->handler : NULL;
#else
    if (current)
    {
        struct dialog * dialog = current->priv;
        if (dialog)
        {
            return dialog->handler;
        }
    }
    return 0;
#endif
}

static void print_dialog_handler_stack()
{
    int x = 50;
    int y = 50;
    struct gui_task * current = gui_task_list.current;
    while (current)
    {
        struct dialog * dialog = current->priv;
        bmp_printf(FONT_MED, x, y, "%8x", dialog->handler);
        y += font_med.height;
        if (y > 450) break;
        current = current->next;
    }
}

void canon_gui_disable_front_buffer()
{
#if !defined(CONFIG_5DC) && !defined(CONFIG_NO_CANON_FRONT_BUFFER_CONTROL)
BMP_LOCK(
    if (WINSYS_BMP_DIRTY_BIT_NEG == 0)
    {
        WINSYS_BMP_DIRTY_BIT_NEG = 1;
    }
)
#endif
}

void canon_gui_enable_front_buffer(int also_redraw)
{
#if !defined(CONFIG_5DC) && !defined(CONFIG_NO_CANON_FRONT_BUFFER_CONTROL)
BMP_LOCK(
    if (WINSYS_BMP_DIRTY_BIT_NEG)
    {
        WINSYS_BMP_DIRTY_BIT_NEG = 0;
        if (also_redraw) redraw();
    }
)
#endif
}

int canon_gui_front_buffer_disabled()
{
#ifdef CONFIG_NO_CANON_FRONT_BUFFER_CONTROL
    return 0;
#else
    return WINSYS_BMP_DIRTY_BIT_NEG;
#endif
}
