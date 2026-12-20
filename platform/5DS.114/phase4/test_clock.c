/* SPDX-License-Identifier: GPL-2.0-or-later
 * Run an ML caller against the actual 5DS.114 calendar binding under Unicorn. */
#include "dryos.h"

_Static_assert(sizeof(struct tm) == 0x28, "5DS calendar size");

int test_clock(void)
{
    struct {
        volatile uint32_t before;
        struct tm now;
        volatile uint32_t after;
    } result;
    result.before = 0x12345678;
    result.after = 0x87654321;
    LoadCalendarFromRTC(&result.now);
    const struct tm *t = &result.now;
    if (result.before != 0x12345678 || result.after != 0x87654321)
        return 1;
    if (t->tm_sec != 59 || t->tm_min != 58 || t->tm_hour != 23 ||
        t->tm_mday != 29 || t->tm_mon != 1 || t->tm_year != 124)
        return 2;
    /* These last four words check the copy, not their hardware semantics. */
    if (t->tm_wday != 4 || t->tm_yday != 59 || t->tm_isdst != 0 || t->tm_gmtoff != -18000)
        return 3;
    return 0;
}
