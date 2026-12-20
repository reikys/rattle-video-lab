#ifndef RVL_NATIVE_GOP_COALESCE_H
#define RVL_NATIVE_GOP_COALESCE_H
#include "native-gop-plan.h"
/* Private scheduling candidate: same verified anchors, fewer decoder opens.
 * Jobs are whole GOP groups; output slots remain globally unique and ordered
 * inside each worker. anchor_for_slot provides actual verified anchor index. */
int rvl_coalesce_plan(const struct rvl_plan *,size_t,unsigned,
                      struct rvl_plan *,size_t anchor_for_slot[RVL_PLAN_TARGETS]);
#endif
