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
