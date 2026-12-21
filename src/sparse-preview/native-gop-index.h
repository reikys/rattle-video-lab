#ifndef RVL_NATIVE_GOP_INDEX_H
#define RVL_NATIVE_GOP_INDEX_H
#include "native-gop-plan.h"
#define RVL_INDEX_MAX_BYTES ((size_t)(4096*96+64))
struct rvl_verified_index {
    uint32_t numerator,denominator;
    size_t count;
    int static_config;
    int cfr24_shape;
    struct rvl_plan_anchor anchors[RVL_PLAN_ANCHORS];
};
/* Strict parsing of own small trusted scanner pipe, not an MP4 parser.
 * The worker must still verify actual IDR packet identity on every seek. */
int rvl_read_index(const char *,size_t,struct rvl_verified_index *);
#endif
