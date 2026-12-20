/* SPDX-License-Identifier: GPL-2.0-or-later
 * Read-only EOS 5DS 1.1.4 settings. The Canon display handlers at
 * FE5FCAE2, FE5FD05E and FE5FC91E use these three distinct properties. */
#include "dryos.h"
#include "property.h"
#include "lens.h"
#include "shoot.h"

static volatile int alo = ALO_OFF;
static volatile int htp;
static volatile int mlu = -1; /* No confirmed mirror setting yet. */

/* FE476366 supplies three bytes. Only the first is the effective mode.
 * The generic PROP_INT would read beyond this payload. */
PROP_HANDLER(PROP_ALO)
{
    if (!buf || len != 3)
        return;
    uint8_t value = *(const uint8_t *)buf;
    if (value <= ALO_OFF)
        alo = value;
}

PROP_HANDLER(PROP_HTP)
{
    if (!buf || len != sizeof(*buf) || ((uintptr_t)buf & 3))
        return;
    uint32_t value = *buf;
    if (value <= 1)
        htp = value;
}

PROP_HANDLER(PROP_MLU)
{
    /* FEDBE02C has seven selectable values. There is no entry for 2.
     * An invalid update must not leave a stale "off" permission. */
    if (!buf || len != sizeof(*buf) || ((uintptr_t)buf & 3))
    {
        mlu = -1;
        return;
    }
    uint32_t value = *buf;
    mlu = (value <= 7 && value != 2) ? (int)value : -1;
}

int get_alo(void) { return alo; }
int get_htp(void) { return htp; }
int get_mlu(void) { return mlu; }
