/* SPDX-License-Identifier: GPL-2.0-or-later
 * Exercise the application assertion path, without walking a real task
 * stack or writing a log. The emulator checks the formatted output. */
#include "init.c"

#if defined(CONFIG_CRASH_LOG) || defined(DRYOS_ASSERT_HANDLER)
#error This test requires the read-only 5DS diagnostic configuration
#endif

int lv = 1;
int shooting_mode = 3;
static int trace_space, requested;

const char *get_current_task_name(void) { return "fixture"; }
void request_crash_log(int type) { requested = type; }

void backtrace_getstr(char *buf, int size)
{
    trace_space = (size > 1 && (size_t)size <= sizeof(assert_msg) &&
                   buf == assert_msg + sizeof(assert_msg) - size && *buf == 0)
                  ? size : -1;
}

int test_debug(char *message)
{
    requested = trace_space = 0;
    ml_assert_handler(message, "test.c", 27, "sample");
    return requested == 2 ? trace_space : -1;
}
