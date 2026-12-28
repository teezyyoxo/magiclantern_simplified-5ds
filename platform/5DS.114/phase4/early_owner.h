/* SPDX-License-Identifier: GPL-2.0-or-later
 * EOS 5DS 1.1.4, isolated V30 profile. The first property can have an
 * initial value before the other five links exist. Follow the existing
 * registration instead of adding a second subscriber or waiting for GUI.
 */
enum {
    STARTUP_SLOT = 0x45a4, FILE_STAGE = 0xfe0f08dd, PROPERTY_MACHINE = 0xa2c8,
    ACTIONS = 0xfe9fb620, LAST_ACTION = 27, REGISTER = 3,
    ADD_SUBSCRIBER = 0xfe34ff1b, PUBLISH_TOKEN = 0xfe0f2a21
};
typedef u32 (*registration_fn)(u32, u32, u32);
typedef u32 (*one_arg_fn)(u32);
static u32 actions[(LAST_ACTION + 1) * 2];
static u32 machine;
extern u32 _bss_end[];
extern void v30_ml_pre_init(void);
extern u32 _text_end[];
void boot_pre_init_task(void);

static int replace_owned_word(u32 address, u32 expected, u32 replacement)
{
    return __atomic_compare_exchange_n((u32 *)address, &expected, replacement,
                                       0, __ATOMIC_RELEASE, __ATOMIC_RELAXED);
}

/* Called by the property manager after it filled the header, before it
 * publishes the token or starts making links. No list access here. */
static u32 publish_power(u32 p)
{
    if (!lifecycle.token && !WORD(0x4914) && !power_pending() &&
        !WORD(NORMAL_OBJECT) && span(p, 84) && WORD(p) == 6 &&
        WORD(p+4) == STOCK_SUBSCRIBER && !WORD(p+8)) {
        lifecycle.token = p;
        WORD(p+4) = (u32)observe_power;
        __asm__ volatile ("dmb sy" ::: "memory");
    }
    return ((one_arg_fn)PUBLISH_TOKEN)(p);
}

static int power_packet(u32 p, u32 bytes)
{
    if (bytes != 40 || !span(p, 40) || WORD(p) != STOCK_SUBSCRIBER ||
        WORD(p+4) || WORD(p+8) != PUBLISH_TOKEN || WORD(p+12) != 6) return 0;
    for (u32 i = 0; i < 6; ++i)
        if (WORD(p+16+4*i) != WORD(0xfe742874+4*i)) return 0;
    return 1;
}

/* The manager owns this packet until the stock handler frees it.
 * Restore its normal table before entering any subscriber callback. */
static u32 register_power(u32 manager, u32 packet, u32 bytes)
{
    if (machine && WORD(PROPERTY_MACHINE) == machine &&
        manager && manager == WORD(0x511c) && power_packet(packet, bytes) &&
        replace_owned_word(machine+16, (u32)actions, ACTIONS)) {
        if (!WORD(0x4914) && !lifecycle.token && !power_pending() && !WORD(NORMAL_OBJECT))
            WORD(packet+8) = (u32)publish_power;
    }
    return ((registration_fn)ADD_SUBSCRIBER)(manager, packet, bytes);
}

/* The DryOS machine allocator and Canon packet allocator need not use
 * the same arena. Exclude the application and OS object table. */
static int machine_shape(u32 p)
{
    if (!span(p, 32) &&
        ((p & 3) || p < (u32)_bss_end || p > 0x2e0df4 - 32)) return 0;
    return WORD(p) == WORD(0x35b4) && WORD(p) && !WORD(p+8) &&
        WORD(p+12) == 0x2357 && WORD(p+16) == ACTIONS &&
        WORD(p+20) == LAST_ACTION && WORD(p+24) == 1 && !WORD(p+28) &&
        WORD(ACTIONS+8*REGISTER+4) == ADD_SUBSCRIBER;
}

#ifdef PRISM_5DS_V32
/* The stock constructor stores this completion pair only after allocating
 * the manager, task, property machine and buffer. On failure 0x511c can
 * still be nonzero. Never dereference it to diagnose a failed start.
 * The stage may run before the notifier sets its separate sent flag. */
enum { MANAGER_OK = 1, MANAGER_MISSING = 2 };
static volatile u32 manager_start;

static int manager_started(int at_stage)
{
    /* Decide once. A later change to the startup words cannot abandon
     * an active window or enable late adoption after a failed start. */
    if (!manager_start) {
        u32 result = (!at_stage || span(WORD(0x511c), 32)) &&
                     WORD(0x512c) == 0xfe0f15bd && WORD(0x5130) == 8
                   ? MANAGER_OK : MANAGER_MISSING;
        u32 unset = 0;
        __atomic_compare_exchange_n(&manager_start, &unset, result,
                                    0, __ATOMIC_RELEASE, __ATOMIC_RELAXED);
    }
    return manager_start == MANAGER_OK;
}
#endif

/* Stage one queues the existing six-key registration. Preserve the order
 * of its file initialization, task creation and all property messages. */
static u32 stage_one(u32 arg)
{
#ifdef PRISM_5DS_V32
    int ready = manager_started(1);
#endif
    if (replace_owned_word(STARTUP_SLOT, (u32)stage_one, FILE_STAGE) &&
#ifdef PRISM_5DS_V32
        ready &&
#endif
        !arg && !machine && !WORD(0x4934) && !WORD(0x4914) && !power_pending()) {
        u32 p = WORD(PROPERTY_MACHINE);
        if (machine_shape(p)) {
            for (u32 i = 0; i < sizeof(actions)/sizeof(*actions); ++i)
                actions[i] = WORD(ACTIONS + 4*i);
            actions[2*REGISTER+1] = (u32)register_power;
            machine = p;
            if (WORD(PROPERTY_MACHINE) != p || !replace_owned_word(p+16, ACTIONS, (u32)actions))
                machine = 0;
        }
    }
    return ((one_arg_fn)FILE_STAGE)(arg);
}

void boot_pre_init_task(void)
{
    u32 prior = WORD(0x46ec);
    v30_ml_pre_init();
    /* The regular ML pre-init must have installed a local dispatch hook
     * into an empty slot. Its exact target is verified in boot replay. */
    u32 hook = WORD(0x46ec);
    if (prior || hook < 0x1cc400 || hook >= (u32)_text_end || WORD(0x4520)) return;
    /* The initialized RAM table contains six triples. Match all of them. */
    for (u32 i = 0; i < 18; ++i)
        if (WORD(0x4594 + 4*i) != WORD(0xfeeaacb4 + 4*i)) return;
    replace_owned_word(STARTUP_SLOT, FILE_STAGE, (u32)stage_one);
}
