/* SPDX-License-Identifier: GPL-2.0-or-later
 * 5DS.114 staged application entry. The ordinary init functions remain
 * linked for host replay. Neither can be selected at runtime.
 */
#include "dryos.h"
#include "boot-hack.h"
#include "fw-signature.h"

#if !defined(PRISM_V9) || !defined(CONFIG_5DS_114) || CONFIG_FW_VERSION != 114 || \
    defined(PRISM_TASK_CORE) || defined(CONFIG_MODULES) || defined(CONFIG_PROP_REQUEST_CHANGE)
#error V9 requires the guarded 5DS.114 application
#endif
_Static_assert(RESTARTSTART == 0x1cc400 && MAIN_FIRMWARE_ADDR == 0xfe0a0000 &&
               CURRENT_CAMERA_SIGNATURE == 0x3cd7c83b &&
               sizeof(struct task) == 0x54 && sizeof(struct task_create) == 20,
               "unexpected V9 profile");

extern struct task_create _tasks_start[], _tasks_end[];
extern uint32_t _bss_end[], _text_end[], ml_used_mem, ml_reserved_mem;
enum { COLD, CREATING, ARMED, RUNNING, PASSED, REJECTED };
enum { SLOTS = 15, STACK = 0x4000, OBJECTS = 0x2e0df4, OBJECT_END = 0x2e8000 };

/* No file, console, GUI, property or heap writes. The observations live
 * for this boot in private BSS. The replay inspects both samples. */
struct snapshot
{
    unsigned slots, free_bytes, stack_margin, screen_ready, screen_slot;
};
static struct
{
    unsigned state, stack_bytes;
    struct snapshot sample[2];
} v9_report;

static void lamp(uint32_t level)
{
    *(volatile uint32_t *)CARD_LED_ADDRESS = level;
    asm volatile ("dsb sy" ::: "memory");
}

static int inventory(void)
{
    uintptr_t end = (uintptr_t)_bss_end;
    if (end <= RESTARTSTART || end > OBJECTS - 0x80010 ||
        ml_used_mem != end - RESTARTSTART || ml_reserved_mem != ml_used_mem ||
        _tasks_end != _tasks_start + SLOTS) return 0;

    unsigned bytes = 0;
    for (unsigned i = 0; i < SLOTS; i++)
    {
        const struct task_create *t = &_tasks_start[i];
        uintptr_t entry = (uintptr_t)t->entry;
        if (entry < RESTARTSTART || entry >= (uintptr_t)_text_end || (entry & 3) ||
            !t->stack_size || t->stack_size > 0x8000 || (t->stack_size & 7)) return 0;
        bytes += t->stack_size;
    }
    v9_report.stack_bytes = bytes;
    return bytes == 151552;
}

static void v9_worker(void *arg);

static int sample(struct snapshot *out)
{
    /* Bound the table and the active descriptor before the ordinary ML
     * check follows self. These are the stock cstart system object bounds. */
    uintptr_t base = MEM(DRYOS_TASK_TABLE);
    unsigned limit = MEM(DRYOS_TASK_LIMIT), used = MEM(DRYOS_TASK_COUNT);
    const struct task *t = current_task;
    uintptr_t addr = (uintptr_t)t;
    if (task_dispatch_hook || limit != DRYOS_TASK_MAX || !used || used > limit ||
        base < OBJECTS || (base & 3) || base > OBJECT_END - limit * sizeof(*t) ||
        addr < base || addr >= base + limit * sizeof(*t) || (addr - base) % sizeof(*t) ||
        !eos5ds_startup_admitted(SLOTS)) return 0;

    uintptr_t sp;
    asm volatile ("mov %0, sp" : "=r" (sp));
    if (t->entry != v9_worker || t->arg != (uintptr_t)&v9_report ||
        t->stackSize != STACK || sp < t->stackStartAddr ||
        sp - t->stackStartAddr > STACK) return 0;

    out->stack_margin = sp - t->stackStartAddr;
    out->slots = limit - used;
    out->free_bytes = GetFreeMemForMalloc();
    /* Only read the two fixed words. Never follow a possibly stale
     * surface pointer. A sleeping display is allowed. */
    out->screen_ready = MEM(0xdb58);
    out->screen_slot = MEM(0xdb5c);
    /* mem.c's preferred malloc reserve. This is a snapshot, not a
     * guarantee of contiguous space or of stack high-water marks. */
    return out->stack_margin >= STACK / 2 && out->free_bytes >= 384 * 1024;
}

static void v9_worker(void *arg)
{
    if (arg != &v9_report) return;
    msleep(500);
    unsigned expected = ARMED;
    if (!__atomic_compare_exchange_n(&v9_report.state, &expected, RUNNING, 0,
                                     __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return;
    msleep(4250);
    if (!inventory() || !sample(&v9_report.sample[0])) goto reject;
    msleep(250);
    if (!sample(&v9_report.sample[1])) goto reject;

    /* One success indication after two completed samples. No retry. */
    lamp(LEDON);
    msleep(600);
    lamp(LEDOFF);
    msleep(300);
    lamp(LEDON);
    msleep(600);
    lamp(LEDOFF);
    __atomic_store_n(&v9_report.state, PASSED, __ATOMIC_RELEASE);
    return;
reject:
    __atomic_store_n(&v9_report.state, REJECTED, __ATOMIC_RELEASE);
}

void v9_pre_init(void)
{
    lamp(LEDOFF);
}

void v9_post_init(void)
{
    unsigned expected = COLD;
    if (!__atomic_compare_exchange_n(&v9_report.state, &expected, CREATING, 0,
                                     __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) return;
    unsigned limit = MEM(DRYOS_TASK_LIMIT), used = MEM(DRYOS_TASK_COUNT);
    uint32_t id = 0;
    if (!task_dispatch_hook && limit == DRYOS_TASK_MAX && used && used < limit)
        id = task_create("ml_init", 0x1e, STACK, v9_worker, &v9_report);
    __atomic_store_n(&v9_report.state, id && !(id & 1) ? ARMED : REJECTED, __ATOMIC_RELEASE);
}
