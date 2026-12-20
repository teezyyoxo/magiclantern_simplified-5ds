#ifndef PRISM_5DS_114_MVR_H
#define PRISM_5DS_114_MVR_H

/* src/mvr.h includes this header even without the bitrate feature.
 * Do not declare a writable recorder layout borrowed from another model. */
#ifdef FEATURE_NITRATE
#error 5DS.114 movie recorder configuration has not been verified
#endif

#endif
