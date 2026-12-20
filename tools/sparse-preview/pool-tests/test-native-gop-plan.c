#include "native-gop-plan.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    const int64_t q[]={0,2,20,28,59};
    struct rvl_plan_anchor a[]={{0,-4,64,32,0},{20,16,160,16,10},{40,36,320,32,20}};
    struct rvl_plan p;
    assert(!rvl_plan_make(&p,q,5,a,3,4096,2));
    assert(p.count==3 && p.jobs[0].anchor_index==2 && p.jobs[1].anchor_index==1);
    assert(p.jobs[0].slots[0]==4 && p.jobs[1].slots[0]==2 && p.jobs[1].slots[1]==3);
    uint64_t y[RVL_PLAN_TARGETS];
    assert(!rvl_plan_offsets(&p,5,3110400,y) && y[0]==0 && y[4]==12441600);
    assert(!rvl_plan_offsets(&p,5,777600,y) && y[4]==3110400);
    assert(rvl_plan_offsets(&p,5,UINT64_MAX,y)<0);
    p.jobs[1].slots[0]=4;
    assert(rvl_plan_offsets(&p,5,777600,y)<0);
    const int64_t dup[]={0,2,2};
    assert(rvl_plan_make(&p,dup,3,a,3,4096,2)<0);
    a[2].pos=170;
    assert(rvl_plan_make(&p,q,5,a,3,4096,2)<0);
    puts("native grouping, range, and nonoverlap checks passed");
    return 0;
}
