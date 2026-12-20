#ifndef RVL_NATIVE_GOP_TIMES_H
#define RVL_NATIVE_GOP_TIMES_H
#include "native-gop-plan.h"
/* Convert rational second lower bounds to exact ceil stream ticks. */
int rvl_gop_times(const char *,uint32_t,uint32_t,int64_t[RVL_PLAN_TARGETS],size_t *);
#endif
