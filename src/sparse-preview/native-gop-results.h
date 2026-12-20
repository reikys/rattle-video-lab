#ifndef RVL_NATIVE_GOP_RESULTS_H
#define RVL_NATIVE_GOP_RESULTS_H
#include "native-gop-plan.h"
struct rvl_gop_results {
    size_t n;
    int64_t lower[RVL_PLAN_TARGETS], actual[RVL_PLAN_TARGETS];
    uint64_t assigned, done;
    uint8_t owner[RVL_PLAN_TARGETS];
};
/* Establish expected slots from the complete plan before any worker spawn. */
int rvl_gop_begin(struct rvl_gop_results *,const struct rvl_plan *,const int64_t *,size_t);
/* Called only after exact declared writes and clean terminal child exit. */
int rvl_gop_accept(struct rvl_gop_results *,size_t,const uint8_t *,const int64_t *,size_t);
/* Finish only if every expected worker slot was returned exactly once. */
int rvl_gop_finish(const struct rvl_gop_results *,int64_t[RVL_PLAN_TARGETS]);
#endif
