#include "native-gop-coalesce.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    const struct rvl_plan in={.count=5,.jobs={{.anchor_index=4,.weight=10,.count=1,.slots={5}},
        {.anchor_index=2,.weight=9,.count=2,.slots={2,3}}, {.anchor_index=3,.weight=5,.count=1,.slots={4}},
        {.anchor_index=0,.weight=2,.count=1,.slots={0}}, {.anchor_index=1,.weight=1,.count=1,.slots={1}}}};
    struct rvl_plan out;size_t k[RVL_PLAN_TARGETS];
    assert(!rvl_coalesce_plan(&in,6,2,&out,k));
    assert(out.count==2&&out.jobs[0].count+out.jobs[1].count==6);
    assert(out.jobs[0].weight+out.jobs[1].weight==27);
    assert(k[0]==0&&k[2]==2&&k[3]==2&&k[4]==3&&k[5]==4);
    for(size_t i=0;i<out.count;i++)for(size_t j=1;j<out.jobs[i].count;j++)
        assert(out.jobs[i].slots[j]>out.jobs[i].slots[j-1]);
    struct rvl_plan bad=in;bad.jobs[4].slots[0]=0;
    assert(rvl_coalesce_plan(&bad,6,2,&out,k)<0);
    bad=in;bad.jobs[0].weight=UINT64_MAX;
    assert(rvl_coalesce_plan(&bad,6,1,&out,k)<0);
    puts("Coalescing reduced worker opens without changing per-slot verified anchors");
    return 0;
}
