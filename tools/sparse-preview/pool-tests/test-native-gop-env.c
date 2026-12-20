#include "native-gop-env.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void)
{
    const struct rvl_plan_anchor a={0,-1024,4294967400,16777216,0};
    struct rvl_plan_job j={.anchor_index=0,.count=32};
    int64_t q[32];
    for(unsigned i=0;i<32;i++){j.slots[i]=(uint8_t)i;q[i]=INT64_MAX-32+i;}
    struct rvl_gop_env e;
    assert(!rvl_gop_job_env(&e,&j,&a,1,q,32,UINT32_MAX,UINT32_MAX));
    assert(!strcmp(e.time_base,"4294967295/4294967295"));
    assert(!strncmp(e.ticks,"9223372036854775775,",20));
    assert(!strncmp(e.anchors,"0:-1024:4294967400:16777216,",28));
    assert(strlen(e.output_slots)==85 && !strcmp(e.output_slots+83,"31"));
    j.slots[31]=30;assert(rvl_gop_job_env(&e,&j,&a,1,q,32,1,12288)<0);
    j.slots[31]=32;assert(rvl_gop_job_env(&e,&j,&a,1,q,32,1,12288)<0);
    j.slots[31]=31;q[31]=1;assert(rvl_gop_job_env(&e,&j,&a,1,q,32,1,12288)<0);
    puts("fixed-slot worker environment, full list and overflow guards passed");
    return 0;
}
