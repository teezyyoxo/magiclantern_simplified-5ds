/* SPDX-License-Identifier: GPL-2.0-or-later
 * Exercise the 5DS handlers through ML's registered callback. All data,
 * tokens and Canon service responses here are synthetic. */
#include "dryos.h"
#include "property.h"
#include "lens.h"
#include "shoot.h"

#ifdef CONFIG_PROP_REQUEST_CHANGE
#error Property writes are outside this test
#endif

#define CHECK(cond) do { if (!(cond)) return __LINE__; } while (0)
_Static_assert(PROP_ALO == 0x8000003d && PROP_HTP == 0x8000004a &&
               PROP_MLU == 0x80000047, "5DS.114 property IDs");

static int errors, registrations, cleanups, duplicate;
static int disabled;
int magic_is_off(void) { return disabled; }
int ml_shutdown_requested;
void eos5ds_display_changed(void) { errors++; }
static unsigned int last_id;
static void *(*deliver)(unsigned, void *, void *, unsigned);
static char marker;

void DryosDebugMsg(int module, int level, const char *fmt, ...) {}
int bmp_printf(uint32_t font, int x, int y, const char *fmt, ...) { errors++; return 0; }

/* Duplicate ALO handlers must share a single registration and cleanup.
 * The two denied properties must never enter Canon's property list. */
PROP_HANDLER(PROP_ALO) { duplicate++; }
PROP_HANDLER(PROP_ISO) { errors++; }
PROP_HANDLER(PROP_MVR_REC_START) { errors++; }

void prop_register_slave(unsigned *ids, unsigned count,
                         void *(*handler)(unsigned, void *, void *, unsigned),
                         void *priv, void (*save)(void *))
{
    registrations++;
    /* property.o also contributes length-only registrations. Check
     * membership and uniqueness independently of that list's size. */
    unsigned seen = 0;
    for (unsigned i = 0; i < count; ++i)
    {
        if (ids[i] == PROP_ISO || ids[i] == PROP_MVR_REC_START)
            errors++;
        for (unsigned j = 0; j < i; ++j)
            if (ids[i] == ids[j])
                errors++;
        if (ids[i] == PROP_ALO) seen |= 1;
        if (ids[i] == PROP_HTP) seen |= 2;
        if (ids[i] == PROP_MLU) seen |= 4;
    }
    if (priv || seen != 7 || !save || !handler)
    {
        errors++;
        return;
    }
    deliver = handler;
    save(&marker);
}

void *_prop_cleanup(void *token, int property)
{
    if (token != &marker)
        errors++;
    cleanups++;
    last_id = property;
    return token;
}

#define SEND(id, buf, len) do { \
    int before = cleanups; \
    CHECK(deliver(id, NULL, buf, len) == &marker); \
    CHECK(!errors && cleanups == before + 1 && last_id == (id)); \
} while (0)

int test_properties(void)
{
    prop_reset_registration();
    prop_update_registration();
    CHECK(!errors && registrations == 1 && deliver);
    CHECK(get_alo() == ALO_OFF && !get_htp() && get_mlu() == -1);
    CHECK(mlu_lock_mirror_if_needed() == -1);

    /* The byte after this three-byte payload is unmapped in run_fixture.py. */
    uint8_t *alo = (uint8_t *)0x11fffd;
    alo[1] = ALO_LOW;
    alo[2] = 1;
    disabled = 1;
    alo[0] = ALO_HIGH;
    SEND(PROP_ALO, alo, 3);
    CHECK(!duplicate && get_alo() == ALO_OFF);
    disabled = 0;
    for (int i = 0; i <= ALO_OFF; i++)
    {
        alo[0] = i;
        SEND(PROP_ALO, alo, 3);
        CHECK(duplicate == i + 1 && get_alo() == i);
    }
    alo[0] = ALO_HIGH;
    SEND(PROP_ALO, alo, 2);
    SEND(PROP_ALO, alo, 4);
    SEND(PROP_ALO, NULL, 3);
    alo[0] = 4;
    SEND(PROP_ALO, alo, 3);
    CHECK(get_alo() == ALO_OFF);

    uint32_t value = 1;
    SEND(PROP_HTP, &value, 4);
    CHECK(get_htp() == 1);
    value = 0;
    SEND(PROP_HTP, &value, 3);
    SEND(PROP_HTP, &value, 5);
    SEND(PROP_HTP, NULL, 4);
    SEND(PROP_HTP, alo, 4);
    value = 0x100;
    SEND(PROP_HTP, &value, 4);
    CHECK(get_htp() == 1);
    value = 0;
    SEND(PROP_HTP, &value, 4);
    CHECK(get_htp() == 0);

    for (value = 0; value <= 8; value++)
    {
        SEND(PROP_MLU, &value, 4);
        CHECK(get_mlu() == ((value == 2 || value == 8) ? -1 : (int)value));
        CHECK(mlu_lock_mirror_if_needed() == (value == 0 ? 0 : -1));
    }
    value = 0;
    SEND(PROP_MLU, &value, 4);
    CHECK(get_mlu() == 0);
    SEND(PROP_MLU, NULL, 4);
    CHECK(get_mlu() == -1 && mlu_lock_mirror_if_needed() == -1);
    SEND(PROP_MLU, &value, 4);
    SEND(PROP_MLU, &value, 3);
    CHECK(get_mlu() == -1);
    SEND(PROP_MLU, &value, 4);
    SEND(PROP_MLU, &value, 5);
    CHECK(get_mlu() == -1);
    SEND(PROP_MLU, &value, 4);
    SEND(PROP_MLU, alo, 4);
    CHECK(get_mlu() == -1);
    value = 7;
    SEND(PROP_MLU, &value, 4);
    SEND(PROP_ISO, &value, 4);
    SEND(PROP_MVR_REC_START, NULL, 0);
    CHECK(get_mlu() == 7 && !get_htp() && get_alo() == ALO_OFF);
    return 0;
}
