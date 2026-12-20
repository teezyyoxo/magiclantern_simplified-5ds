/* SPDX-License-Identifier: GPL-2.0-or-later
 * Report cached configuration only. No direct EDMAC register access.
 */
#include "dryos.h"
#include "edmac.h"

uint32_t shamem_read(uint32_t addr)
{
    /* FE416614 uses the low 19 bits. The actual mirror is smaller.
     * Validate the window before masking and use ONE snapshot of the
     * slot so a second pointer fetch cannot redirect the read. */
    uint32_t offset = addr - 0xd0000000u;
    if ((offset & 3) || offset >= ENGIO_MIRROR_SIZE)
        return -1;
    uint32_t base = MEM(ENGIO_MIRROR_SLOT);
    if (base != ENGIO_MIRROR_BASE)
        return -1;
    return MEM(base + offset);
}

static uint32_t cached_field(uint32_t channel, uint32_t field)
{
    /* ML's first two banks match FEA35354 records 0..13 (write)
     * and 25..36 (read). Reject the holes and all other banks. */
    uint32_t slot = channel & 15;
    if (channel >= 32 || slot == 7 || slot > 13)
        return -1;
    uint32_t bank = channel < 16 ? 0xd0004000 : 0xd0026000;
    return shamem_read(bank + (slot << 8) + field);
}

uint32_t edmac_get_flags(uint32_t channel)   { return cached_field(channel, 0x04); }
uint32_t edmac_get_address(uint32_t channel) { return cached_field(channel, 0x08); }
uint32_t edmac_get_length(uint32_t channel)  { return cached_field(channel, 0x10); }
