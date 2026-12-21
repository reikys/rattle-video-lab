#include "native-gop-index.h"
#include <errno.h>
#include <limits.h>
#include <string.h>
static int getnum(const char **at,const char *end,uint64_t cap,uint64_t *value,char sep)
{
    const char *p=*at;
    uint64_t n=0;
    if(p==end||*p<'0'||*p>'9')return -EINVAL;
    do {
        unsigned dig=(unsigned)(*p-'0');
        if(n>cap/10||(n==cap/10&&dig>cap%10))return -ERANGE;
        n=n*10+dig;
        p++;
    } while(p<end&&*p>='0'&&*p<='9');
    if(p==end||*p!=sep)return -EINVAL;
    *at=p+1;*value=n;
    return 0;
}
int rvl_read_index(const char *text,size_t size,struct rvl_verified_index *out)
{
    if(!text||!out||!size||size>RVL_INDEX_MAX_BYTES)return -EINVAL;
    const char *p=text,*end=p+size;
    struct rvl_verified_index r={0};
    uint64_t num,den;
    if(getnum(&p,end,INT_MAX,&num,'/')<0||getnum(&p,end,INT_MAX,&den,'\n')<0||!num||!den)
        return -EINVAL;
    r.numerator=(uint32_t)num;r.denominator=(uint32_t)den;
    while(p<end){
        const char cfr[]="static-config=1\ncfr24-shape=1\n";
        if((size_t)(end-p)==sizeof(cfr)-1 && !memcmp(p,cfr,sizeof(cfr)-1)){
            r.static_config=1;
            r.cfr24_shape=1;
            break;
        }
        const char trailer[]="static-config=1\n";
        if((size_t)(end-p)==sizeof(trailer)-1 && !memcmp(p,trailer,sizeof(trailer)-1)){
            r.static_config=1;
            break;
        }
        uint64_t pts,dts,pos,bytes;
        if(r.count>=RVL_PLAN_ANCHORS||getnum(&p,end,INT64_MAX,&pts,':')<0||p==end)return -EINVAL;
        const int neg=*p=='-';
        if(neg)p++;
        if(getnum(&p,end,INT64_MAX,&dts,':')<0||getnum(&p,end,INT64_MAX,&pos,':')<0||
           getnum(&p,end,UINT64_C(16777216),&bytes,'\n')<0||!bytes||(!neg&&dts>pts))
            return -EINVAL;
        const struct rvl_plan_anchor a={.pts=(int64_t)pts,.dts=neg?-(int64_t)dts:(int64_t)dts,
            .pos=(int64_t)pos,.size=(uint32_t)bytes,.ordinal=(uint32_t)r.count};
        if(!r.count && a.pts!=0)return -EINVAL;
        const size_t i=r.count;
        if(i&&(a.pts<=r.anchors[i-1].pts||a.dts<=r.anchors[i-1].dts||
           pos<(uint64_t)r.anchors[i-1].pos+r.anchors[i-1].size))return -EINVAL;
        r.anchors[r.count++]=a;
    }
    if(!r.count)return -EINVAL;
    *out=r;
    return 0;
}
