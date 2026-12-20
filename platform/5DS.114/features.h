// #include "all_features.h"

/* InitializeScreen allocates one RGBA and two YUV surfaces. This path
 * only belongs to the full application, never the private task renderer. */
#ifndef PRISM_TASK_CORE
#define FEATURE_VRAM_RGBA
#endif

#if defined(CONFIG_RESTORE_AFTER_FORMAT) || defined(FEATURE_BOOTFLAG_MENU) || defined(CONFIG_DUMPER_BOOTFLAG)
#error 5DS.114 boot flag changes and restore after format are unsupported
#endif

#if defined(FEATURE_TRAP_FOCUS) || defined(FEATURE_FPS_OVERRIDE) || defined(FEATURE_MAGIC_ZOOM)
#error 5DS.114 lacks verified focus feedback, sensor timing and HD DMA interfaces
#endif

#if !defined(CONFIG_ENGIO_READ_ONLY) || defined(CONFIG_DIGIC_POKE) || \
    defined(CONFIG_EDMAC_MEMCPY) || defined(CONFIG_EDMAC_RAW_SLURP) || \
    defined(FEATURE_EXPO_ISO_DIGIC) || defined(FEATURE_LV_DISPLAY_GAIN) || \
    defined(FEATURE_IMAGE_EFFECTS) || defined(FEATURE_SHUTTER_FINE_TUNING)
#error 5DS.114 does not support ENGIO changes or DMA transfers
#endif

#if !defined(CONFIG_DUAL_DIGIC) || !defined(CONFIG_DIGIC_VI) || \
    defined(CONFIG_7D_MASTER) || defined(CONFIG_ML_RPC) || defined(CONFIG_FIXUP_BOOT_MEMORY)
#error 5DS.114 requires the dual DIGIC 6 loader without foreign processor services
#endif
