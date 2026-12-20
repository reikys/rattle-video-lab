#include "native-gop-env.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void)
{
    const struct rvl_plan_anchor a[]={{0,-4,64,32,0},{20,16,160,16,10}};
    struct rvl_plan_job j={.anchor_index=0,.count=2,.slots={0,2}};
    int64_t lower[]={1,12,24};
    size_t by[RVL_PLAN_TARGETS]={0,0,1};
    struct rvl_gop_env e;
    assert(!rvl_gop_bundle_env(&e,&j,a,2,lower,3,by,1,12288));
    assert(!strcmp(e.output_slots,"0,2")&&!strcmp(e.ticks,"1,24"));
    assert(!strcmp(e.anchors,"0:-4:64:32,20:16:160:16"));
    by[0]=1;assert(rvl_gop_bundle_env(&e,&j,a,2,lower,3,by,1,12288)<0);
    by[0]=0;by[2]=2;assert(rvl_gop_bundle_env(&e,&j,a,2,lower,3,by,1,12288)<0);
    puts("Multiple authoritative anchors per reused worker passed environment validation");
    return 0;
}
