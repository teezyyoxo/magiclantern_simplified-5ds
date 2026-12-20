/* SPDX-License-Identifier: GPL-2.0-or-later
 * Build the ordinary pre-init and hook with a single inert override.
 * The ROM replay stops before a task entry or context switch runs. */
#include "init.c"

/* The isolated hook fixture has no shutdown task. */
int ml_shutdown_requested;

#if !defined(CONFIG_NEW_DRYOS_TASK_HOOKS) || !defined(CONFIG_TASK_STRUCT_V2)
#error Wrong 5DS dispatch ABI
#endif

_Static_assert(sizeof(struct context) == 0x40, "5DS initial frame");
_Static_assert(__builtin_offsetof(struct context, pc) == 0x38, "saved PC");
_Static_assert(__builtin_offsetof(struct task, context) == 0x50, "saved context");

static void replacement(void) {}
TASK_OVERRIDE(gui_main_task, replacement);

thunk test_dispatch(int started)
{
    ml_started = started;
    boot_pre_init_task();
    return replacement;
}
