#include "native-gop-env.h"
#include <errno.h>
#include <inttypes.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
static int put(char *buf,size_t size,size_t *at,const char *format,...)
{
    if(*at>=size)return -ERANGE;
    va_list a;
    va_start(a,format);
    const int n=vsnprintf(buf+*at,size-*at,format,a);
    va_end(a);
    if(n<0 || (size_t)n>=size-*at)return -ERANGE;
    *at+=(size_t)n;
    return 0;
}
static int make_job_env(struct rvl_gop_env *result,const struct rvl_plan_job *j,
                    const struct rvl_plan_anchor *anchors,size_t m,const int64_t *lower,size_t n,
                    const size_t *per_slot,uint32_t numerator,uint32_t denominator)
{
    if(!result||!j||!anchors||!lower||n<1||n>RVL_PLAN_TARGETS||m<1||m>RVL_PLAN_ANCHORS||
       j->anchor_index>=m||j->count<1||j->count>n||!numerator||!denominator)
        return -EINVAL;
    struct rvl_gop_env env={0};
    size_t t=0,k=0,s=0,b=0;
    size_t prev_anchor=0;
    if(put(env.time_base,sizeof(env.time_base),&b,"%"PRIu32"/%"PRIu32,numerator,denominator)<0)
        return -ERANGE;
    for(size_t i=0;i<j->count;i++){
        const unsigned slot=j->slots[i];
        const char *sep=i?",":"";
        if(slot>=n || (i&&(slot<=j->slots[i-1] || lower[slot]<=lower[j->slots[i-1]])))
            return -EINVAL;
        const size_t index=per_slot?per_slot[slot]:j->anchor_index;
        if(index>=m || (i&&index<prev_anchor))return -EINVAL;
        const struct rvl_plan_anchor *a=&anchors[index];
        if(!a->size||a->pts<0||a->pos<0||a->dts==INT64_MIN||a->dts>a->pts||lower[slot]<a->pts)
            return -EINVAL;
        prev_anchor=index;
        if(put(env.ticks,sizeof(env.ticks),&t,"%s%"PRId64,sep,lower[slot])<0 ||
           put(env.output_slots,sizeof(env.output_slots),&s,"%s%u",sep,slot)<0 ||
           put(env.anchors,sizeof(env.anchors),&k,"%s%"PRId64":%"PRId64":%"PRId64":%"PRIu32,
               sep,a->pts,a->dts,a->pos,a->size)<0)
            return -ERANGE;
    }
    *result=env;
    return 0;
}

int rvl_gop_job_env(struct rvl_gop_env *out,const struct rvl_plan_job *j,
         const struct rvl_plan_anchor *a,size_t m,const int64_t *lower,size_t n,
         uint32_t num,uint32_t den)
{
    return make_job_env(out,j,a,m,lower,n,NULL,num,den);
}
int rvl_gop_bundle_env(struct rvl_gop_env *out,const struct rvl_plan_job *j,
         const struct rvl_plan_anchor *a,size_t m,const int64_t *lower,size_t n,
         const size_t per_slot[RVL_PLAN_TARGETS],uint32_t num,uint32_t den)
{
    if(!per_slot)return -EINVAL;
    return make_job_env(out,j,a,m,lower,n,per_slot,num,den);
}
