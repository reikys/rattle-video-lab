#ifndef RVL_NATIVE_GOP_ENV_H
#define RVL_NATIVE_GOP_ENV_H
#include "native-gop-plan.h"
struct rvl_gop_env {
    char ticks[RVL_PLAN_TARGETS*21];
    char anchors[RVL_PLAN_TARGETS*85];
    char output_slots[RVL_PLAN_TARGETS*3];
    char time_base[2*11+1];
};
/* Values only; caller clears the environment and applies its fixed whitelist. */
int rvl_gop_job_env(struct rvl_gop_env *,const struct rvl_plan_job *,
                    const struct rvl_plan_anchor *,size_t,const int64_t *,size_t,uint32_t,uint32_t);
int rvl_gop_bundle_env(struct rvl_gop_env *,const struct rvl_plan_job *,
    const struct rvl_plan_anchor *,size_t,const int64_t *,size_t,
    const size_t[RVL_PLAN_TARGETS],uint32_t,uint32_t);
#endif
