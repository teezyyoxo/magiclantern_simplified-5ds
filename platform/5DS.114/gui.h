#ifndef _cameraspecific_gui_h_
#define _cameraspecific_gui_h_

/* 5DS.114 static candidates, pending physical event capture. The Thumb
 * dispatcher at FE2FC7F8 maps event numbers to Canon dialog commands.
 * The Phase 4 task does not hook or inject button events. */
#define BGMT_WHEEL_UP            0x00  /* sub dial left */
#define BGMT_WHEEL_DOWN          0x01  /* sub dial right */
#define BGMT_WHEEL_LEFT          0x02  /* main dial left */
#define BGMT_WHEEL_RIGHT         0x03  /* main dial right */
#define BGMT_PRESS_SET           0x04
#define BGMT_UNPRESS_SET         0x05
#define BGMT_MENU                0x06
#define BGMT_INFO                0x07
#define BGMT_PLAY                0x0b
#define BGMT_TRASH               0x0d
#define BGMT_PRESS_ZOOM_IN       0x12
#define BGMT_Q                   0x1d  /* UNAVI */
#define BGMT_LV                  0x1e  /* LV/movie start, context dependent */
#define BGMT_UNPRESS_UDLR        0x37
#define BGMT_PRESS_UP            0x38
#define BGMT_PRESS_RIGHT         0x3b
#define BGMT_PRESS_LEFT          0x3c
#define BGMT_PRESS_DOWN          0x3f
#define BGMT_PRESS_HALFSHUTTER   0x50
#define GMT_GUICMD_PRESS_BUTTON_SOMETHING 0x54
#define GMT_OLC_INFO_CHANGED     0x6a  /* FE2FD95E calls copyOlcDataToStorage */

#define INFO_BTN_NAME "INFO"
#define Q_BTN_NAME "Q"

#endif
