// #include "all_features.h"

/* InitializeScreen allocates one RGBA and two YUV surfaces. This path
 * only belongs to the full application, never the private task renderer. */
#ifndef PRISM_TASK_CORE
#define FEATURE_VRAM_RGBA
#endif

#if defined(FEATURE_TRAP_FOCUS) || defined(FEATURE_FPS_OVERRIDE) || defined(FEATURE_MAGIC_ZOOM)
#error 5DS.114 lacks verified focus feedback, sensor timing and HD DMA interfaces
#endif
