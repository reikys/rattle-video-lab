#ifndef RVL_BATCH_PTS_H
#define RVL_BATCH_PTS_H
#include "batch-plan.h"
int rvl_batch_cfr24_targets(const struct rvl_batch_plan *,uint64_t [RVL_BATCH_MAX_TIMES]);
int rvl_batch_pts(const unsigned char *,size_t,const struct rvl_batch_plan *,uint64_t [RVL_BATCH_MAX_TIMES]);
#endif
