#include "native-gop-times.h"
#include <errno.h>
#include <limits.h>
#include <string.h>
static int decimal(const char **source,uint64_t *out)
{
    const char *s=*source;
    uint64_t n=0;
    if(*s<'0'||*s>'9')return -EINVAL;
    do {
        unsigned digit=(unsigned)(*s-'0');
        if(n>UINT64_MAX/10||(n==UINT64_MAX/10&&digit>UINT64_MAX%10))return -ERANGE;
        n=n*10+digit;s++;
    } while(*s>='0'&&*s<='9');
    *source=s;*out=n;return 0;
}
int rvl_gop_times(const char *p,uint32_t num,uint32_t den,int64_t out[RVL_PLAN_TARGETS],size_t *count)
{
    if(!p||!*p||!num||!den||!out||!count||strlen(p)>2048)return -EINVAL;
    int64_t q[RVL_PLAN_TARGETS];
    size_t n=0;
    for(;;){
        uint64_t a,b;
        if(n>=RVL_PLAN_TARGETS||decimal(&p,&a)<0||*p!='/')return -EINVAL;
        p++;
        if(decimal(&p,&b)<0||!b)return -EINVAL;
        const __uint128_t lhs=(__uint128_t)a*den, rhs=(__uint128_t)b*num;
        const __uint128_t ceil=lhs/rhs+(lhs%rhs!=0);
        if(ceil>INT64_MAX||(n&&(int64_t)ceil<=q[n-1]))return -ERANGE;
        q[n++]=(int64_t)ceil;
        if(!*p)break;
        if(*p!=','||!p[1])return -EINVAL;
        p++;
    }
    memcpy(out,q,n*sizeof(*q));*count=n;return 0;
}
int rvl_gop_align_cfr24(int64_t *p,size_t n)
{
    if(!p||!n||n>RVL_PLAN_TARGETS)return -EINVAL;
    int64_t rounded[RVL_PLAN_TARGETS];
    for(size_t i=0;i<n;i++){
        if(p[i]<0||p[i]>INT64_MAX-INT64_C(511))return -ERANGE;
        rounded[i]=(p[i]+INT64_C(511))&~INT64_C(511);
        if(i&&rounded[i]<=rounded[i-1])return -ERANGE;
    }
    memcpy(p,rounded,n*sizeof(*rounded));
    return 0;
}
int rvl_gop_advance_cfr24_idr(int64_t *p,size_t n,const struct rvl_plan_anchor *a,size_t m)
{
    if(!p||!n||n>RVL_PLAN_TARGETS||!a||!m||m>RVL_PLAN_ANCHORS||a[0].pts!=0)return -EINVAL;
    for(size_t k=1;k<m;k++)
        if(a[k].pts<=a[k-1].pts || (a[k].pts&INT64_C(511)))return -EINVAL;
    int64_t exact[RVL_PLAN_TARGETS];
    memcpy(exact,p,n*sizeof(*exact));
    int rc=rvl_gop_align_cfr24(exact,n);
    if(rc<0)return rc;
    size_t anchor=0;
    for(size_t i=0;i<n;i++){
        while(anchor+1<m&&a[anchor+1].pts<=exact[i])++anchor;
        if(a[anchor].pts==exact[i])p[i]=exact[i];
    }
    return 0;
}
