/* SPDX-License-Identifier: GPL-2.0-or-later
 * Included only in the privately staged 5DS.114 diagnostics. The restart probes use stack.
 * One short tick is half of one v5 on-delay. Numeric labels are local to a wait.
 */
#if !defined(CONFIG_5DS_114) || !defined(PRISM_STAGE) || PRISM_STAGE < 0 || PRISM_STAGE > 14
#error Expected a 5DS.114 diagnostic stage (0 through 14)
#endif

#define PRISM_BEGIN \
    "mrs r0, CPSR\n" \
    "movw r1, #0x089c\n" \
    "movt r1, #0xd20b\n"
#define PRISM_END "msr APSR_nzcvq, r0\n"
#define PRISM_ON \
    "movw r2, #2\n" "movt r2, #0xd\n" "str r2, [r1]\n" "dsb sy\n"
#define PRISM_OFF \
    "movw r2, #3\n" "movt r2, #0xc\n" "str r2, [r1]\n" "dsb sy\n"
#define PRISM_WAIT(count) \
    "mov r2, #" #count "\n" "1: subs r2, r2, #1\n" "bne 1b\n"
#define PRISM_SHORT PRISM_WAIT(0x00800000)
#define PRISM_LONG  PRISM_WAIT(0x01800000)
#define PRISM_GAP   PRISM_WAIT(0x02000000)
#define PRISM_PULSE(duration) PRISM_ON duration PRISM_OFF PRISM_SHORT

/* The compiler owns register allocation when the marker is in loader C code. */
#define PRISM_C_MARKER(name, pattern) \
    asm volatile (#name ":\n" PRISM_BEGIN pattern PRISM_END \
                  #name "_end:\n" ::: "r0", "r1", "r2", "cc", "memory")

#if PRISM_STAGE >= 5
/* Basic asm only in the naked function. Check both sides of the marker
 * against the linked clear loop, ROM copies and branch patcher. */
#include "consts.h"
#if defined(__thumb__) || defined(POSITION_INDEPENDENT) || \
    CARD_LED_ADDRESS != 0xD20B089C || LEDON != 0xD0002 || LEDOFF != 0xC0003
#error Expected fixed ARM entry and the reviewed 5DS.114 LED encodings
#endif
#if PRISM_STAGE == 5
#define ML_DIAG_RESTART_ENTRY \
    "prism_restart_entry:\n" "push {r0-r3}\n" PRISM_BEGIN \
    PRISM_OFF PRISM_GAP PRISM_PULSE(PRISM_SHORT) \
    PRISM_PULSE(PRISM_LONG) PRISM_PULSE(PRISM_SHORT) PRISM_ON \
    PRISM_END "pop {r0-r3}\n" "prism_restart_entry_end:\n"
#elif PRISM_STAGE == 6
/* Same size and delay as V7b. Signal only after the last BSS store. */
#define ML_DIAG_BSS_CLEARED \
    "prism_bss_cleared:\n" "push {r0-r3}\n" PRISM_BEGIN \
    PRISM_OFF PRISM_GAP PRISM_PULSE(PRISM_LONG) \
    PRISM_PULSE(PRISM_SHORT) PRISM_PULSE(PRISM_SHORT) PRISM_ON \
    PRISM_END "pop {r0-r3}\n" "prism_bss_cleared_end:\n"
#elif PRISM_STAGE == 7
/* V7d. Both ROM regions must be intact before any branch patch. */
#define ML_DIAG_ROM_COPIED \
    "prism_rom_copied:\n" "push {r0-r3}\n" PRISM_BEGIN \
    PRISM_OFF PRISM_GAP PRISM_PULSE(PRISM_SHORT) \
    PRISM_PULSE(PRISM_SHORT) PRISM_PULSE(PRISM_LONG) PRISM_ON \
    PRISM_END "pop {r0-r3}\n" "prism_rom_copied_end:\n"
#elif PRISM_STAGE == 8
/* V7e. Four patch calls have returned. Two dark ticks before the first
 * long pulse keep the complete marker at 12 ticks like V7b through V7d. */
#define ML_DIAG_BRANCHES_PATCHED \
    "prism_branches_patched:\n" "push {r0-r3}\n" PRISM_BEGIN \
    PRISM_OFF PRISM_WAIT(0x01000000) PRISM_PULSE(PRISM_LONG) \
    PRISM_PULSE(PRISM_SHORT) PRISM_PULSE(PRISM_LONG) PRISM_ON \
    PRISM_END "pop {r0-r3}\n" "prism_branches_patched_end:\n"
#elif PRISM_STAGE == 9
/* V7f. Same 12 ticks as V7e, after the inner sync and before BLX R4. */
#define ML_DIAG_CACHE_RETURNED \
    "prism_cache_returned:\n" "push {r0-r3}\n" PRISM_BEGIN \
    PRISM_OFF PRISM_WAIT(0x01000000) PRISM_PULSE(PRISM_SHORT) \
    PRISM_PULSE(PRISM_LONG) PRISM_PULSE(PRISM_LONG) PRISM_ON \
    PRISM_END "pop {r0-r3}\n" "prism_cache_returned_end:\n"
#elif PRISM_STAGE >= 10
/* Address only, for checking the cache return and the transfer in the ELF. */
#define ML_DIAG_CACHE_RETURNED "prism_reloc_handoff:\n"
#if PRISM_STAGE == 10
/* V7g. The relocated Thumb BLX has switched to this ARM wrapper.
 * Avoid using the new SP. The wrapper loads R3 and the first two
 * pre_cstart instructions replace R0 and R1 before reading either. */
#define ML_DIAG_RELOCATED_STARTUP \
    asm volatile ("prism_relocated_startup:\n" "mov r3, r2\n" PRISM_BEGIN \
                  PRISM_OFF PRISM_WAIT(0x01000000) PRISM_PULSE(PRISM_LONG) \
                  PRISM_PULSE(PRISM_LONG) PRISM_PULSE(PRISM_SHORT) PRISM_ON \
                  PRISM_END "mov r2, r3\n" "prism_relocated_startup_end:\n" \
                  ::: "r0", "r1", "r2", "r3", "cc", "memory")
#else
/* The ARM task probes reuse two literals to stay in the V7g allocation. */
#define PRISM_TASK_ON \
    "ldr r3, =0xd0002\n" "str r3, [r12]\n" "dsb sy\n"
#define PRISM_TASK_OFF \
    "ldr r3, =0xc0003\n" "str r3, [r12]\n" "dsb sy\n"
#define PRISM_TASK_WAIT(count) \
    "mov r3, #" #count "\n" "1: subs r3, r3, #1\n" "bne 1b\n"
#define PRISM_TASK_PULSE(count) \
    PRISM_TASK_ON PRISM_TASK_WAIT(count) PRISM_TASK_OFF
#if PRISM_STAGE == 11
/* V7h. Three arguments are live. The first two loads and compare after
 * the probe overwrite R3, R12 and NZCV. Keep the original 12 ticks. */
#define PRISM_CREATE_PULSE(count) PRISM_TASK_PULSE(count) PRISM_TASK_WAIT(0x00800000)
#define ML_DIAG_CREATE_ENTRY \
    asm volatile ("prism_create_entry:\n" \
                  "movw r12, #0x089c\n" "movt r12, #0xd20b\n" \
                  PRISM_TASK_OFF PRISM_TASK_WAIT(0x01000000) \
                  PRISM_CREATE_PULSE(0x00800000) PRISM_CREATE_PULSE(0x00800000) \
                  PRISM_CREATE_PULSE(0x00800000) PRISM_CREATE_PULSE(0x01800000) \
                  PRISM_TASK_ON "prism_create_entry_end:\n" \
                  ::: "r3", "r12", "cc", "memory")
#elif PRISM_STAGE >= 12
#define PRISM_INIT_PULSE(count) PRISM_TASK_PULSE(count) PRISM_TASK_WAIT(0x00400000)
#if PRISM_STAGE == 12
/* V7i. R3 carries the fourth argument. The compiler must preserve it
 * before this asm. Use half ticks in the task and finish dark like
 * boot_pre_init_task. The validator checks the linked save and handoff. */
#define ML_DIAG_INIT_ENTRY \
    asm volatile ("prism_init_entry:\n" \
                  "movw r12, #0x089c\n" "movt r12, #0xd20b\n" \
                  PRISM_TASK_OFF PRISM_TASK_WAIT(0x00800000) \
                  PRISM_INIT_PULSE(0x00400000) PRISM_INIT_PULSE(0x00400000) \
                  PRISM_INIT_PULSE(0x00c00000) PRISM_TASK_PULSE(0x00400000) \
                  "prism_init_entry_end:\n" ::: "r3", "r12", "cc", "memory")
#elif PRISM_STAGE == 13
/* V7j. After the pre-init stage store, signal short-long-short-short.
 * Leave one dark unit before the original LED-off store and return. */
#define ML_DIAG_PRE_INIT \
    asm volatile ("prism_pre_init:\n" \
                  "movw r12, #0x089c\n" "movt r12, #0xd20b\n" \
                  PRISM_TASK_OFF PRISM_TASK_WAIT(0x00800000) \
                  PRISM_INIT_PULSE(0x00400000) PRISM_INIT_PULSE(0x00c00000) \
                  PRISM_INIT_PULSE(0x00400000) PRISM_INIT_PULSE(0x00400000) \
                  "prism_pre_init_end:\n" ::: "r3", "r12", "cc", "memory")
#elif PRISM_STAGE == 14
/* V7k. After Canon init returns and the post-init stage is stored,
 * signal long-short-short-short before the existing sleep-based loop. */
#define ML_DIAG_POST_INIT \
    asm volatile ("prism_post_init:\n" \
                  "movw r12, #0x089c\n" "movt r12, #0xd20b\n" \
                  PRISM_TASK_OFF PRISM_TASK_WAIT(0x00800000) \
                  PRISM_INIT_PULSE(0x00c00000) PRISM_INIT_PULSE(0x00400000) \
                  PRISM_INIT_PULSE(0x00400000) PRISM_INIT_PULSE(0x00400000) \
                  "prism_post_init_end:\n" ::: "r3", "r12", "cc", "memory")
#endif
#endif
#endif
#endif
#elif PRISM_STAGE == 0
#define ML_DIAG_ENTRY \
    "MOVW R0, #0x089C\n" \
"MOVT R0, #0xD20B\n" \
"MOV R3, #5\n" \
"prism_v5_blink:\n" \
"MOVW R1, #0x0002\n" \
"MOVT R1, #0x000D\n" \
"STR R1, [R0]\n" \
"DSB SY\n" \
"MOV R2, #0x01000000\n" \
"prism_v5_on_delay:\n" \
"SUBS R2, R2, #1\n" \
"BNE prism_v5_on_delay\n" \
"MOVW R1, #0x0003\n" \
"MOVT R1, #0x000C\n" \
"STR R1, [R0]\n" \
"DSB SY\n" \
"MOV R2, #0x01000000\n" \
"prism_v5_off_delay:\n" \
"SUBS R2, R2, #1\n" \
"BNE prism_v5_off_delay\n" \
"SUBS R3, R3, #1\n" \
"BNE prism_v5_blink\n"
#else
#define ML_DIAG_ENTRY "prism_entry:\n" PRISM_BEGIN PRISM_ON PRISM_SHORT PRISM_OFF PRISM_GAP PRISM_END
#if PRISM_STAGE == 1
#define ML_DIAG_XOR_OK "prism_xor_passed:\n" PRISM_BEGIN PRISM_PULSE(PRISM_LONG) PRISM_END "prism_xor_passed_end:\n"
#elif PRISM_STAGE == 2
#define ML_DIAG_SIGNATURE_OK PRISM_C_MARKER(prism_signature_passed, PRISM_PULSE(PRISM_SHORT) PRISM_PULSE(PRISM_SHORT))
#elif PRISM_STAGE == 3
#define ML_DIAG_HANDOFF PRISM_C_MARKER(prism_before_handoff, PRISM_OFF PRISM_GAP PRISM_PULSE(PRISM_LONG) PRISM_PULSE(PRISM_SHORT) PRISM_ON)
#elif PRISM_STAGE == 4
/* Symbol only. V7 probes live exclusively in the inner payload. */
#define ML_DIAG_HANDOFF asm volatile ("prism_transfer:\n" ::: "memory")
#endif
#endif
