/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4. One finite DryOS task, no GUI, properties or files.
 */
#include "dryos.h"
#include "fw-signature.h"

#if !defined(CONFIG_5DS_114) || CONFIG_FW_VERSION != 114 || !defined(PRISM_TASK_CORE)
#error V8a requires the 5DS.114 minimal task profile
#endif
#if defined(CONFIG_MODULES) || defined(CONFIG_TSKMON) || defined(CONFIG_PROP_REQUEST_CHANGE) || \
    defined(CONFIG_STATE_OBJECT_HOOKS) || defined(CONFIG_CONFIG_FILE) || defined(FEATURE_VRAM_RGBA)
#error Unexpected V8a feature
#endif
_Static_assert(RESTARTSTART == 0x1cc400 && MAIN_FIRMWARE_ADDR == 0xfe0a0000 &&
               CURRENT_CAMERA_SIGNATURE == 0x3cd7c83b && sizeof(struct task_create) == 20,
               "wrong V8a boot profile");

enum { COLD, CREATING, ARMED, RUNNING, DONE, REJECTED };
static unsigned v8a_state;

static inline void lamp(uint32_t level)
{
    *(volatile uint32_t *)CARD_LED_ADDRESS = level;
    asm volatile ("dsb sy" ::: "memory");
}

static void v8a_worker(void *arg)
{
    if (arg != &v8a_state) return;
    /* This task can run before task_create returns. Yield once. If the
     * creator hasn't published a valid result by then, stay silent. */
    msleep(500);
    unsigned expected = ARMED;
    if (!__atomic_compare_exchange_n(&v8a_state, &expected, RUNNING, 0,
                                     __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return;

#ifdef PRISM_V8B
    /* Keep V8a's 500 ms publication deadline. Only the successful worker
     * waits longer. Do not hold the shared lamp or block Canon init. */
    msleep(4500);
#endif
    /* Both profiles use the same five pulses. */
    static const uint16_t duration[] = {150, 150, 450, 450, 150};
    for (unsigned i = 0; i < COUNT(duration); ++i)
    {
        if (i) msleep(150);
        lamp(LEDON);
        msleep(duration[i]);
        lamp(LEDOFF);
    }
    __atomic_store_n(&v8a_state, DONE, __ATOMIC_RELEASE);
}
TASK_CREATE("ml_init", v8a_worker, &v8a_state, 0x1e, 0x4000);

void boot_pre_init_task(void)
{
    lamp(LEDOFF);
}

void boot_post_init_task(void)
{
    extern struct task_create _tasks_start[], _tasks_end[];
    unsigned expected = COLD;
    if (!__atomic_compare_exchange_n(&v8a_state, &expected, CREATING, 0,
                                     __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return;

    /* Snapshot only. No waiting in Canon init and no retries. */
    unsigned limit = *(const volatile uint32_t *)DRYOS_TASK_LIMIT;
    unsigned used = *(const volatile uint32_t *)DRYOS_TASK_COUNT;
    uint32_t id = 0;
    if (limit && limit <= DRYOS_TASK_MAX && used && used < limit &&
        _tasks_end == _tasks_start + 1)
    {
        const struct task_create *t = _tasks_start;
        id = task_create(t->name, t->priority, t->stack_size, t->entry, t->arg);
    }
    __atomic_store_n(&v8a_state, id && !(id & 1) ? ARMED : REJECTED, __ATOMIC_RELEASE);
}
