/* SPDX-License-Identifier: GPL-2.0-or-later
 * Included only by the 5DS.114 V7a entry object. The preceding cache sync
 * already uses 24 bytes at this SP. Keep alignment and use 16 of those bytes.
 */
#if !defined(CONFIG_5DS_114) || defined(POSITION_INDEPENDENT)
#error V7a requires the fixed 5DS.114 ARM entry
#endif
#include "consts.h"
#define ML_DIAG_INNER_ENTRY prism_inner_marker

.macro prism_level value, delay
    movw r2, #:lower16:\value
    movt r2, #:upper16:\value
    str r2, [r1]
    dsb sy
    mov r2, #\delay
1:  subs r2, r2, #1
    bne 1b
.endm

.macro prism_inner_marker
prism_inner_entry:
    push {r0-r3}
    mrs r0, CPSR
    movw r1, #:lower16:CARD_LED_ADDRESS
    movt r1, #:upper16:CARD_LED_ADDRESS
    prism_level LEDOFF, 0x02000000
    .rept 2
    prism_level LEDON,  0x01800000
    prism_level LEDOFF, 0x00800000
    .endr
    /* Restore the loader's post-signature LED state. */
    movw r2, #:lower16:LEDON
    movt r2, #:upper16:LEDON
    str r2, [r1]
    dsb sy
    msr APSR_nzcvq, r0
    pop {r0-r3}
prism_inner_entry_end:
.endm
