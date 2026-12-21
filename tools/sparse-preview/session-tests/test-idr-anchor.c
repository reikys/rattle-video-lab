#include "native-gop-times.h"
#include "native-gop-plan.h"
#include "batch-pts.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define OK(x) do {if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
int main(void){
    // Three real-shape IDR anchors. The request one quarter frame before
    // 4s selects the 4s IDR, not a frame in the previous interval.
    const struct rvl_plan_anchor idrs[]={
        {.pts=0,.dts=-1024,.pos=10,.size=2,.ordinal=0},
        {.pts=49152,.dts=48128,.pos=30,.size=2,.ordinal=1},
        {.pts=98304,.dts=97280,.pos=50,.size=2,.ordinal=2}};
    int64_t a[RVL_PLAN_TARGETS];size_t len=0;
    struct rvl_plan p;
    OK(rvl_gop_times("383/96,767/96",1,12288,a,&len)==0&&len==2);
    OK(a[0]==49024&&a[1]==98176);
    OK(rvl_plan_make(&p,a,len,idrs,3,100,513)==0);
    OK(p.count==2&&p.jobs[0].anchor_index==0&&p.jobs[1].anchor_index==1);
    OK(rvl_gop_advance_cfr24_idr(a,len,idrs,3)==0);
    OK(a[0]==49152&&a[1]==98304);
    OK(rvl_plan_make(&p,a,len,idrs,3,100,513)==0);
    OK(p.count==2&&p.jobs[0].anchor_index==1&&p.jobs[1].anchor_index==2);
    struct rvl_batch_plan tp={.unique_count=2,.unique={{383u,96u},{767u,96u}}};
    uint64_t points[RVL_BATCH_MAX_TIMES];
    OK(rvl_batch_cfr24_targets(&tp,points)==0&&points[0]==(uint64_t)a[0]&&points[1]==(uint64_t)a[1]);
    int64_t ordinary[]={0,512,513,24303,49152,49281};
    int64_t before[6];
    memcpy(before,ordinary,sizeof before);
    OK(rvl_gop_advance_cfr24_idr(ordinary,6,idrs,3)==0);
    OK(!memcmp(before,ordinary,sizeof before));
    struct rvl_plan_anchor invalid[]={idrs[0],idrs[2],idrs[1]};
    OK(rvl_gop_advance_cfr24_idr(ordinary,6,invalid,3)==-EINVAL);
    OK(!memcmp(before,ordinary,sizeof before));
    int64_t valid[]={0,512,513,49152};
    OK(rvl_gop_align_cfr24(valid,4)==0&&valid[0]==0&&valid[1]==512&&valid[2]==1024&&valid[3]==49152);
    int64_t aliases[]={1,511},rev[]={1024,512},range[]={0,INT64_MAX},negative[]={-1,512};
    OK(rvl_gop_align_cfr24(aliases,2)==-ERANGE&&aliases[0]==1&&aliases[1]==511);
    OK(rvl_gop_align_cfr24(rev,2)==-ERANGE&&rev[0]==1024&&rev[1]==512);
    OK(rvl_gop_align_cfr24(range,2)==-ERANGE&&range[0]==0&&range[1]==INT64_MAX);
    OK(rvl_gop_align_cfr24(negative,2)==-ERANGE&&negative[0]==-1&&negative[1]==512);
    OK(rvl_gop_align_cfr24(NULL,1)==-EINVAL&&rvl_gop_align_cfr24(valid,0)==-EINVAL);
    puts("strict CFR24 plans from the exact output PTS; aliases/range rejected transactionally");
    return 0;
}
