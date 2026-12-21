#ifndef RVL_NATIVE_GOP_TIMES_H
#define RVL_NATIVE_GOP_TIMES_H
#include "native-gop-plan.h"
/* Convert rational second lower bounds to exact ceil stream ticks. */
int rvl_gop_times(const char *,uint32_t,uint32_t,int64_t[RVL_PLAN_TARGETS],size_t *);
/* Optional strict CFR24 decoder planning only; never use with standard fallback. */
int rvl_gop_align_cfr24(int64_t *,size_t);
/* Leaves non-IDR requests byte-identical. Anchors must be audited. */
int rvl_gop_advance_cfr24_idr(int64_t *,size_t,const struct rvl_plan_anchor *,size_t);
#endif
