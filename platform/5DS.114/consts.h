/*
 *  EOS 5DS, Canon 1.1.4
 */
#ifndef EOS5DS_114_CONSTS_H
#define EOS5DS_114_CONSTS_H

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

/* 5DS.114 Thumb get_malloc_info at FE4C3E60, called by FE333A0A.
 * src/mem.c reads total (+8) and allocated (+0x1c). */
#define MALLOC_STRUCT_ADDR 0x22bdc

/* ENGINE_MIRROR at FEA09AF8, installed by FE4165D4. */
#define ENGIO_MIRROR_SLOT 0xa6e8
#define ENGIO_MIRROR_BASE 0x41d80000
#define ENGIO_MIRROR_SIZE 0x60000

/* Task array, configured capacity and active count. See RAM 800015E4,
 * 80001632, 800016DC and 80001824. FE0EE33E requests 119 slots. */
#define DRYOS_TASK_TABLE 0x467c
#define DRYOS_TASK_LIMIT 0x46b0
#define DRYOS_TASK_COUNT 0x4644
#define DRYOS_TASK_MAX 119

/* GuiMainTask copies 28 bytes at FE12B1F4 and bounds the index at
 * FE12B222. The table contains Thumb pointers. */
#define GMT_FUNCTABLE 0xfe743808
#define GMT_NFUNCS 7

/* Controller dispatch at FE48CE12. The RAM initializer copied from
 * FEEAA720 holds CtrlMan at DA7C and DIALOG at DA9C. */
#define WINSYS_CONTROLLER_SIGNATURE 0xfee984b3
#define WINSYS_DIALOG_SIGNATURE 0xfee984bb
#define WINSYS_WINDOW_SIGNATURE 0xfee984c2
#define WINSYS_DIALOG_CONTROLLER 0xfe48c779
#define WINSYS_LIVEVIEW_HANDLER 0xfe3945f5

/* The GUI lock passes 0 for display on and 1 for off to FE46189E,
 * which stores a byte at 4BB4 + 1. This reports the requested state. */
#define DISPLAY_IS_ON (*(const volatile uint8_t *)0x4bb5 == 0)
/* RefreshVrmsSurface passes 0x5bb08 + 0x10 to XimrExe at FE45CF8E. */
#define XIMR_CONTEXT ((void *)0x5bb18)

/* Named IMG_VRAM1..4 descriptors at FEA09B64, stride 12.
 * These reservations do not establish buffer order or pixel format. */
#define YUV422_LV_BUFFER_1 0x7f02e000
#define YUV422_LV_BUFFER_2 0x7f422800
#define YUV422_LV_BUFFER_3 0x7f817000
#define YUV422_LV_BUFFER_4 0x7fc0b800

#ifndef __ASSEMBLER__
/* FE52FE00, default output path. Read the root once and tolerate a
 * missing descriptor during startup. No buffer redirection on 5DS. */
static inline unsigned int eos5ds_display_buffer(void)
{
    const volatile unsigned int *display =
        *(const volatile unsigned int * const volatile *)0xa4bc;
    if (!display) return 0;
    return display[3] == 1 ? display[0x78 / 4] : display[0x70 / 4];
}
#define YUV422_LV_BUFFER_DISPLAY_ADDR eos5ds_display_buffer()
#endif

/* Polling policy used by the DIGIC 6 ports. No sub-tick precision assumed. */
#define MIN_MSLEEP 11

/* Read-only candidates. Metering start / timer / end at FE200956,
 * FE200976 and FE200998. The lvae_setcontrolbv handler stores a
 * halfword at FE264872. Neither flag authorizes a property change. */
#define HALFSHUTTER_PRESSED (*(const volatile uint32_t *)0x5d8c)
#define CONTROL_BV (*(const volatile uint16_t *)0x552d4)

/* Active mode, not the pending request at +0x60. See the Thumb getter
 * FE480052 and the store at FE48004C. Read-only until hardware review. */
#define CURRENT_GUI_MODE (*(const volatile uint32_t *)0x6f24)
#define GUIMODE_PLAY 1  /* START_PLAY_MODE, FE6E0170 */
#define GUIMODE_MENU 2  /* START_MENU_MODE, FE6DFE52 */
#define GUIMODE_FOCUS_MODE 10 /* START_MENU_AF_MODE, FE6E0DAA. 9 is drive. */
#define PLAY_MODE (gui_state == GUISTATE_PLAYMENU && CURRENT_GUI_MODE == GUIMODE_PLAY)
#define MENU_MODE (gui_state == GUISTATE_PLAYMENU && CURRENT_GUI_MODE == GUIMODE_MENU)

#define NUM_PICSTYLES 11 // Digic 6 with 11 picstyles / three sharpness sliders

/* Still-photo limits. Use only the stock flash compensation range.
 * src/lens.c maps the 1/8000 s shutter entry to raw code 160. */
#define FASTEST_SHUTTER_SPEED_RAW 160
#define MAX_AE_EV 5
#define FLASH_MIN_EV (-3)
#define FLASH_MAX_EV 3
#define CANON_SHUTTER_RATING 150000
#define AUDIO_MONITORING_HEADPHONES_CONNECTED 0 /* No headphone jack */
#define COLOR_FG_NONLV COLOR_WHITE

/* Daylight matrix for model 80000382 from modules/raw_video/mlv_rec/dng/
 * camera_id.h, ColorMatrix2. src/raw.c exposes one daylight matrix. */
#define CAM_COLORMATRIX1 \
     6250, 10000,  -711, 10000, -808, 10000, \
    -5153, 10000, 12794, 10000, 2636, 10000, \
    -1249, 10000,  2198, 10000, 5610, 10000

// Statically identified; runtime hook ABI unverified.
// #define DRYOS_ASSERT_HANDLER 0x00005C78
#endif
