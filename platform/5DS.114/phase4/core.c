/* SPDX-License-Identifier: GPL-2.0-or-later
 * Project Prism, 5DS.114. Offline task/renderer integration only.
 * Keep the camera display, event hooks, property and file APIs out of this core.
 */
#include "dryos.h"
#include "font_direct.h"
#include "disp_direct.h"
#include "fw-signature.h"

#if !defined(CONFIG_5DS_114) || !defined(PRISM_TASK_CORE) || CONFIG_FW_VERSION != 114
#error This core is for the 5DS.114 task build only
#endif
#if defined(CONFIG_PROP_REQUEST_CHANGE) || defined(CONFIG_RESTORE_AFTER_FORMAT) || \
    defined(CONFIG_AUTOBACKUP_ROM) || defined(CONFIG_CRASH_LOG) || defined(CONFIG_TSKMON) || \
    defined(CONFIG_MODULES) || defined(CONFIG_STATE_OBJECT_HOOKS) || defined(CONFIG_CONFIG_FILE)
#error Unexpected camera service enabled
#endif
_Static_assert(RESTARTSTART == 0x1cc400 && MAIN_FIRMWARE_ADDR == 0xfe0a0000 &&
               CURRENT_CAMERA_SIGNATURE == 0x3cd7c83b, "wrong boot profile");
_Static_assert(sizeof(struct task_create) == 20, "unexpected task descriptor");

enum { WIDTH = 224, HEIGHT = 48 };
/* One bit per pixel, MSB first. Exposed to the host replay by symbol name. */
uint8_t prism_screen[HEIGHT][WIDTH / 8];
volatile uint32_t prism_task_result;
volatile uint32_t prism_mode;
volatile uint32_t prism_ready;

void disp_set_pixel(uint32_t x, uint32_t y, uint32_t color)
{
    if (x < WIDTH && y < HEIGHT)
    {
        uint8_t mask = 0x80u >> (x & 7);
        uint8_t *pixel = &prism_screen[y][x >> 3];
        if (color) *pixel |= mask;
        else *pixel &= ~mask;
    }
}

static void draw_header(void *arg)
{
    (void)arg;
    font_draw(4, 4, 1, 1, "PRISM  /  MAGIC LANTERN");
    font_draw(4, 16, 1, 1, "EOS 5DS   Canon 1.1.4");
    for (int x = 4; x < WIDTH - 4; x++)
        disp_set_pixel(x, 28, 1);
}
INIT_FUNC("prism_header", draw_header);

static void prism_init(void *arg)
{
    extern struct task_create _init_funcs_start[], _init_funcs_end[];
    if (arg != prism_screen) return;

    for (struct task_create *fn = _init_funcs_start; fn < _init_funcs_end; ++fn)
        fn->entry(fn->arg);

    /* Only the active mode word is sampled. No property handlers installed. */
    uint32_t mode = CURRENT_GUI_MODE;
    prism_mode = mode;
    char *name = mode == GUIMODE_PLAY ? "Playback" :
                 mode == GUIMODE_MENU ? "Canon menu" : "Other";
    font_draw(4, 35, 1, 1, "GUI mode");
    font_draw(100, 35, 1, 1, name);
    asm volatile ("dmb sy" ::: "memory");
    prism_ready = 1;
}
TASK_CREATE("ml_init", prism_init, prism_screen, 0x1e, 0x4000);

void boot_pre_init_task(void)
{
    /* The normal loader turns the shared lamp on before transferring control. */
    *(volatile uint32_t *)CARD_LED_ADDRESS = LEDOFF;
}

void boot_post_init_task(void)
{
    extern struct task_create _tasks_start[], _tasks_end[];
    /* Exactly one worker. A returned task ID alone never marks it ready. */
    if (_tasks_end != _tasks_start + 1) return;
    const struct task_create *task = _tasks_start;
    prism_task_result = task_create(task->name, task->priority, task->stack_size,
                                    task->entry, task->arg);
}
