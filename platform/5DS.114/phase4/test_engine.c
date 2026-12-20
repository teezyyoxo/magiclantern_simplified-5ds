/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "dryos.h"
#include "edmac.h"

uint32_t test_engine(uint32_t op, uint32_t arg)
{
    switch (op)
    {
        case 0: return shamem_read(arg);
        case 1: return edmac_get_flags(arg);
        case 2: return edmac_get_address(arg);
        case 3: return edmac_get_length(arg);
        default: return -1;
    }
}
