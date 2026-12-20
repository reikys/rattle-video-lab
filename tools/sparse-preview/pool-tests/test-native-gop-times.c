#include "native-gop-times.h"
#include <stdio.h>
#include <assert.h>
int main(void)
{
    int64_t q[RVL_PLAN_TARGETS];size_t n;
    assert(!rvl_gop_times("21/100,11/5,541/100,46/5,59/5,801/50,92/5",1,12288,q,&n));
    assert(n==7 && q[0]==2581 && q[1]==27034 && q[6]==226100);
    assert(!rvl_gop_times("18446744073709551615/18446744073709551615",UINT32_MAX,UINT32_MAX,q,&n));
    assert(n==1 && q[0]==1);
    assert(rvl_gop_times("0/1,0/2",1,12288,q,&n)<0);
    assert(rvl_gop_times("1/0",1,12288,q,&n)<0);
    assert(rvl_gop_times("1/2,",1,12288,q,&n)<0);
    assert(rvl_gop_times("18446744073709551616/1",1,12288,q,&n)<0);
    assert(rvl_gop_times("18446744073709551615/1",1,12288,q,&n)<0);
    puts("exact rational seek ticks, monotonicity and large-input rejection passed");
    return 0;
}
