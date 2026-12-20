#include "native-gop-plan.h"
#include <errno.h>
#include <string.h>
#define MAX_FILE UINT64_C(1073741824)
#define MAX_PACKET UINT32_C(16777216)
int rvl_plan_make(struct rvl_plan *out,const int64_t *req,size_t n,const struct rvl_plan_anchor *a,size_t m,
                  uint64_t file_size,uint64_t overhead)
{
    if(!out || !req || !a || n<1 || n>RVL_PLAN_TARGETS || m<1 || m>RVL_PLAN_ANCHORS ||
       !file_size || file_size>MAX_FILE || !overhead || overhead>INT64_MAX || a[0].pts!=0)
        return -EINVAL;
    for(size_t i=0;i<n;i++)if(req[i]<0 || (i&&req[i]<=req[i-1]))return -EINVAL;
    for(size_t i=0;i<m;i++){
        const struct rvl_plan_anchor *p=&a[i];
        if(p->dts==INT64_MIN || p->dts>p->pts || p->pos<0 || !p->size || p->size>MAX_PACKET ||
           p->size>file_size || (uint64_t)p->pos>file_size-p->size || p->ordinal>=RVL_PLAN_ANCHORS)
            return -EINVAL;
        if(i){
            const struct rvl_plan_anchor *prev=&a[i-1];
            if(p->pts<=prev->pts || p->dts<=prev->dts || p->ordinal<=prev->ordinal ||
               (uint64_t)p->pos<(uint64_t)prev->pos+prev->size)
                return -EINVAL;
        }
    }
    struct rvl_plan temp={0};
    size_t at=0;
    for(size_t i=0;i<n;i++){
        while(at+1<m && a[at+1].pts<=req[i])at++;
        if(!temp.count || temp.jobs[temp.count-1].anchor_index!=at)
            temp.jobs[temp.count++].anchor_index=at;
        struct rvl_plan_job *j=&temp.jobs[temp.count-1];
        j->slots[j->count++]=(uint8_t)i;
        j->weight=(uint64_t)(req[i]-a[at].pts)+overhead;
    }
    for(size_t i=1;i<temp.count;i++){
        struct rvl_plan_job j=temp.jobs[i];
        size_t k=i;
        while(k && temp.jobs[k-1].weight<j.weight){temp.jobs[k]=temp.jobs[k-1];k--;}
        temp.jobs[k]=j;
    }
    memcpy(out,&temp,sizeof(temp));
    return 0;
}
int rvl_plan_offsets(const struct rvl_plan *p,size_t n,uint64_t frame,uint64_t offsets[RVL_PLAN_TARGETS])
{
    if(!p || !offsets || n<1 || n>RVL_PLAN_TARGETS || !frame || n>INT64_MAX/frame || p->count>n)
        return -EINVAL;
    uint64_t seen=0;
    for(size_t j=0;j<p->count;j++){
        const struct rvl_plan_job *job=&p->jobs[j];
        if(!job->count || job->count>n)return -EINVAL;
        for(size_t k=0;k<job->count;k++){
            size_t slot=job->slots[k];
            if(slot>=n || (seen&(UINT64_C(1)<<slot)))return -EINVAL;
            seen|=UINT64_C(1)<<slot;
        }
    }
    if(seen!=(UINT64_C(1)<<n)-1)return -EINVAL;
    for(size_t i=0;i<n;i++)offsets[i]=i*frame;
    return 0;
}
