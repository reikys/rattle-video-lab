#include "native-gop-coalesce.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    const uint64_t weights[]={45,45,45,40,40,40,35,35,35,16};
    struct rvl_plan input={.count=sizeof(weights)/sizeof(*weights)},out;
    size_t a[RVL_PLAN_TARGETS];
    for(size_t i=0;i<input.count;i++) {
        input.jobs[i].slots[0]=(uint8_t)i;
        input.jobs[i].count=1;input.jobs[i].weight=weights[i];
        input.jobs[i].anchor_index=i;
    }
    assert(!rvl_coalesce_plan(&input,input.count,4,&out,a));
    assert(out.count==4);
    uint64_t max=0,total=0;
    for(size_t k=0;k<out.count;k++) {
        uint64_t w=0;
        for(size_t i=0;i<out.jobs[k].count;i++) {
            const size_t slot=out.jobs[k].slots[i];
            assert(a[slot]==slot);
            w+=weights[slot];
        }
        assert(w==out.jobs[k].weight);
        if(w>max)max=w;
        total+=w;
    }
    assert(max<115 && total==376);
    printf("Ten grouped weights, unchanged exact assignment; peak planning weight baseline 115, repaired %llu\n",(unsigned long long)max);
}
