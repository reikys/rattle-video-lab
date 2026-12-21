#include "cfr-audit.h"
#include "sps-progressive.h"
#include <errno.h>
#include <limits.h>
static int one_vcl(const uint8_t *p,size_t n,unsigned w,unsigned pid)
{
    if(!p || !n || (w!=1&&w!=2&&w!=4))return 0;
    unsigned vcl=0;
    size_t at=0;
    while(at<n){
        if(n-at<w)return 0;
        uint32_t z=0;
        for(unsigned k=0;k<w;k++)z=(z<<8)|p[at++];
        if(!z || z>n-at || (p[at]&128))return 0;
        const unsigned type=p[at]&31u;
        switch(type){
        case 1: case 5:
            /* first_mb_in_slice == 0 begins with the ue(v) code bit '1'.
             * Reject packets containing multiple VCL NALs, including slices
             * of a single real frame; this guard is deliberately conservative. */
            if(z<2 || !rvl_single_slice_binding(p+at+1,z-1,pid) || ++vcl!=1)return 0;
            if(type==5&&!(p[at]&96))return 0;
            break;
        case 6: case 9: case 12: break; /* SEI, AUD, filler */
        default:return 0; /* parameter changes, extensions or unknown kinds */
        }
        at+=z;
    }
    return vcl==1;
}

int rvl_cfr_note(struct rvl_cfr_audit *a,const uint8_t *p,size_t n,unsigned w,unsigned pid,int64_t pts,int64_t dts)
{
    if(!a || a->failed)return -EINVAL;
    if(pts<0 || (pts&511) || dts==INT64_MIN || (a->n && dts<=a->last_dts) ||
       a->n>=RVL_CFR_MAX_PICTURES || (uint64_t)pts/512>=RVL_CFR_MAX_PICTURES ||
       !one_vcl(p,n,w,pid)){
        a->failed=1;return -EINVAL;
    }
    const unsigned i=(unsigned)(pts/512);
    const uint64_t bit=UINT64_C(1)<<(i%64);
    if(a->seen[i/64]&bit){a->failed=1;return -EINVAL;}
    a->seen[i/64]|=bit;a->n++;a->last_dts=dts;
    return 0;
}

int rvl_cfr_completed(const struct rvl_cfr_audit *a,unsigned declared)
{
    if(!a||a->failed||!declared||declared>RVL_CFR_MAX_PICTURES||a->n!=declared)return 0;
    unsigned full=declared/64,rem=declared%64;
    for(unsigned i=0;i<full;i++)if(a->seen[i]!=UINT64_MAX)return 0;
    if(rem && a->seen[full]!=(UINT64_C(1)<<rem)-1)return 0;
    return 1;
}
