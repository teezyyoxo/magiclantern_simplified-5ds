/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "dryos.h"
#include "propvalues.h"

/* No verified 5DS movie recorder layout. Defer optional work throughout
 * recording instead of reading occupancy or byte counters from Canon RAM. */
int is_mvr_buffer_almost_full(void)
{
    return !NOT_RECORDING;
}
