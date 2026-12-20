#include "native-gop-coalesce.h"
#include <errno.h>
#include <string.h>

enum { LANES=4, IMPROVEMENT_PASSES=8 };

static void rank_lanes(uint64_t rank[LANES],const uint64_t load[LANES],size_t lanes)
{
    memset(rank,0,LANES*sizeof(*rank));
    for(size_t i=0;i<lanes;i++){
        size_t k=i;
        while(k&&rank[k-1]<load[i]){rank[k]=rank[k-1];--k;}
        rank[k]=load[i];
    }
}
static int improves(const uint64_t a[LANES],const uint64_t b[LANES])
{
    for(size_t k=0;k<LANES;k++){
        if(a[k]!=b[k])return a[k]<b[k];
    }
    return 0;
}
int rvl_coalesce_plan(const struct rvl_plan *in,size_t n,unsigned width,
                      struct rvl_plan *out,size_t anchor_for_slot[RVL_PLAN_TARGETS])
{
    if(!in||!out||!anchor_for_slot||!width||width>LANES||!n||n>RVL_PLAN_TARGETS||
       !in->count||in->count>n)return -EINVAL;
    uint64_t ignored[RVL_PLAN_TARGETS],load[LANES]={0};
    if(rvl_plan_offsets(in,n,1,ignored)<0)return -EINVAL;
    struct rvl_plan p={0};
    size_t owner[RVL_PLAN_TARGETS],anchors[RVL_PLAN_TARGETS],slots[RVL_PLAN_TARGETS],counts[LANES]={0};
    p.count=width<in->count?width:in->count;
    uint64_t total=0;

    for(size_t i=0;i<in->count;i++){
        const struct rvl_plan_job *const j=&in->jobs[i];
        if(j->anchor_index>=RVL_PLAN_ANCHORS||!j->weight)return -EINVAL;
        if(i&&j->weight>in->jobs[i-1].weight)return -EINVAL;
        if(UINT64_MAX-total<j->weight)return -ERANGE;
        total+=j->weight;
        size_t k=0;
        for(size_t x=1;x<p.count;x++)if(load[x]<load[k])k=x;
        load[k]+=j->weight;++counts[k];owner[i]=k;
        for(size_t x=0;x<j->count;x++){
            slots[j->slots[x]]=i;
            anchors[j->slots[x]]=j->anchor_index;
        }
    }
    /* A fixed bounded repair of greedy placement, not data-dependent timing.
     * Swaps keep each IDR's requests together and can improve the last lane
     * without increasing either the worker-count or decode budget. */
    for(unsigned pass=0;pass<IMPROVEMENT_PASSES;pass++){
        uint64_t best[LANES],better_load[LANES];
        size_t from=in->count, to=in->count, dst=0;
        rank_lanes(best,load,p.count);
        for(size_t i=0;i<in->count;i++) {
            const size_t a=owner[i];
            const uint64_t w=in->jobs[i].weight;
            for(size_t j=i+1;j<in->count;j++){
                const size_t b=owner[j];if(a==b)continue;
                const uint64_t v=in->jobs[j].weight; if(v==w)continue;
                uint64_t trial[LANES],order[LANES];
                memcpy(trial,load,sizeof trial);
                trial[a]=load[a]-w+v;trial[b]=load[b]-v+w;
                rank_lanes(order,trial,p.count);
                if(improves(order,best)){
                    memcpy(best,order,sizeof best);memcpy(better_load,trial,sizeof load);
                    from=i;to=j;dst=b;
                }
            }
            if(counts[a]<2)continue;
            for(size_t b=0;b<p.count;b++){
                if(a==b)continue;
                uint64_t trial[LANES],order[LANES];
                memcpy(trial,load,sizeof trial);
                trial[a]-=w; trial[b]+=w;
                rank_lanes(order,trial,p.count);
                if(improves(order,best)){
                    memcpy(best,order,sizeof best);memcpy(better_load,trial,sizeof load);
                    from=i;to=in->count;dst=b;
                }
            }
        }
        if(from==in->count)break;
        const size_t src=owner[from];
        if(to<in->count) owner[to]=src;
        else {--counts[src];++counts[dst];}
        owner[from]=dst;memcpy(load,better_load,sizeof load);
    }
    for(size_t i=0;i<p.count;i++)p.jobs[i].weight=load[i];
    for(size_t slot=0;slot<n;slot++){
        struct rvl_plan_job *const j=&p.jobs[owner[slots[slot]]];
        j->slots[j->count++]=(uint8_t)slot;
    }
    if(rvl_plan_offsets(&p,n,1,ignored)<0)return -EINVAL;
    memcpy(anchor_for_slot,anchors,n*sizeof(*anchors));
    *out=p;
    return 0;
}
