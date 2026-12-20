#include "native-gop-results.h"
#include <errno.h>
#include <string.h>
static uint64_t slotmask(size_t n){return (UINT64_C(1)<<n)-1;}
int rvl_gop_begin(struct rvl_gop_results *out,const struct rvl_plan *p,const int64_t *lower,size_t n)
{
    if(!out||!p||!lower||n<1||n>RVL_PLAN_TARGETS||p->count<1||p->count>n)return -EINVAL;
    struct rvl_gop_results r={.n=n};
    for(size_t i=0;i<n;i++){
        if(lower[i]<0||(i&&lower[i]<=lower[i-1]))return -EINVAL;
        r.lower[i]=lower[i];
    }
    for(size_t j=0;j<p->count;j++){
        const struct rvl_plan_job *job=&p->jobs[j];
        if(job->count<1||job->count>n)return -EINVAL;
        for(size_t k=0;k<job->count;k++){
            const unsigned at=job->slots[k];
            if(at>=n||(k&&at<=job->slots[k-1])||(r.assigned&(UINT64_C(1)<<at)))return -EINVAL;
            r.assigned|=UINT64_C(1)<<at;r.owner[at]=(uint8_t)j;
        }
    }
    if(r.assigned!=slotmask(n))return -EINVAL;
    *out=r;
    return 0;
}
int rvl_gop_accept(struct rvl_gop_results *r,size_t owner,const uint8_t *outslot,const int64_t *ts,size_t count)
{
    if(!r||!outslot||!ts||r->n<1||r->n>RVL_PLAN_TARGETS||owner>=RVL_PLAN_TARGETS||count<1||count>r->n)
        return -EINVAL;
    uint64_t newbits=0,owned=0;
    for(size_t i=0;i<r->n;i++)if(r->owner[i]==owner)owned|=UINT64_C(1)<<i;
    for(size_t i=0;i<count;i++){
        const unsigned j=outslot[i];
        if(j>=r->n||(i&&j<=outslot[i-1])||r->owner[j]!=owner||ts[i]<r->lower[j])
            return -EINVAL;
        const uint64_t bit=UINT64_C(1)<<j;
        if((r->done|newbits)&bit)return -EINVAL;
        newbits|=bit;
    }
    if(!owned||newbits!=owned)return -EINVAL;
    for(size_t i=0;i<count;i++)r->actual[outslot[i]]=ts[i];
    r->done|=newbits;
    return 0;
}
int rvl_gop_finish(const struct rvl_gop_results *r,int64_t out[RVL_PLAN_TARGETS])
{
    if(!r||!out||r->n<1||r->n>RVL_PLAN_TARGETS||r->done!=slotmask(r->n))return -EINVAL;
    for(size_t i=1;i<r->n;i++)if(r->actual[i]<=r->actual[i-1])return -EINVAL;
    memcpy(out,r->actual,r->n*sizeof(*out));
    return 0;
}
