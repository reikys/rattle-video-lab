#include "native-gop-results.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    const int64_t q[]={0,2,20,28,59};
    struct rvl_plan_anchor a[]={{0,-4,64,32,0},{20,16,160,16,10},{40,36,320,32,20}};
    struct rvl_plan p;struct rvl_gop_results r;int64_t out[RVL_PLAN_TARGETS];
    assert(!rvl_plan_make(&p,q,5,a,3,4096,2));
    assert(!rvl_gop_begin(&r,&p,q,5));
    assert(rvl_gop_finish(&r,out)<0);
    uint8_t bad[]={0};int64_t z[]={0};
    assert(rvl_gop_accept(&r,0,bad,z,1)<0 && r.done==0);
    uint8_t k0[]={4};int64_t t0[]={63};
    assert(!rvl_gop_accept(&r,0,k0,t0,1));
    assert(rvl_gop_accept(&r,0,k0,t0,1)<0);
    uint8_t k1[]={2,3};int64_t t1[]={24,30};
    assert(rvl_gop_accept(&r,1,k1,t1,1)<0);
    assert(!rvl_gop_accept(&r,1,k1,t1,2));
    uint8_t k2[]={0,1};int64_t t2[]={0,3};
    assert(!rvl_gop_accept(&r,2,k2,t2,2) && !rvl_gop_finish(&r,out));
    assert(out[0]==0&&out[1]==3&&out[2]==24&&out[3]==30&&out[4]==63);
    r.actual[2]=r.actual[1];assert(rvl_gop_finish(&r,out)<0);
    puts("guarded result ownership, completeness, ordering and exact grouping passed");
    return 0;
}
