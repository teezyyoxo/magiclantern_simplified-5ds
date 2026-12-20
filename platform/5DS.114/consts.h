/*
 *  EOS 5DS, Canon 1.1.4
 */

#define CARD_LED_ADDRESS            0xD20B089C
#define LEDON                       0xD0002
#define LEDOFF                      0xC0003

#define BR_PRE_CSTART     0xFE0A00A4 // call to function just before cstart
#define BR_CSTART         0xFE0A00FE // b.w to cstart, end of firmware_entry
#define BR_BZERO32        0xFE0EE31A
#define BR_CREATE_ITASK   0xFE0EE36E


// Constants for copying and modifying ROM code before transferring control,
// see boot-d678.c
// If you define CSTART_LEN boot logic does more complicated things and
// may save you space; this is only needed on some cams (D6 only so far).
#define FIRMWARE_ENTRY_LEN 0x140
#define CSTART_LEN         0xa0

/* Active mode, not the pending request at +0x60. See the Thumb getter
 * FE480052 and the store at FE48004C. Read-only until hardware review. */
#define CURRENT_GUI_MODE (*(const volatile uint32_t *)0x6f24)
#define GUIMODE_PLAY 1  /* START_PLAY_MODE, FE6E0170 */
#define GUIMODE_MENU 2  /* START_MENU_MODE, FE6DFE52 */
#define PLAY_MODE (gui_state == GUISTATE_PLAYMENU && CURRENT_GUI_MODE == GUIMODE_PLAY)
#define MENU_MODE (gui_state == GUISTATE_PLAYMENU && CURRENT_GUI_MODE == GUIMODE_MENU)

#define NUM_PICSTYLES 11 // Digic 6 with 11 picstyles / three sharpness sliders

// Statically identified; runtime hook ABI unverified.
// #define DRYOS_ASSERT_HANDLER 0x00005C78
