#include "batch-pts.h"
#include <errno.h>
#include <string.h>

int rvl_batch_cfr24_targets(const struct rvl_batch_plan *p,uint64_t out[RVL_BATCH_MAX_TIMES]){
    uint64_t values[RVL_BATCH_MAX_TIMES];
    if(!p||!out||!p->unique_count||p->unique_count>RVL_BATCH_MAX_TIMES)return -EINVAL;
    for(unsigned i=0;i<p->unique_count;i++){
        const uint64_t n=(uint64_t)p->unique[i].num*UINT64_C(24),d=p->unique[i].den;
        if(!d)return -EINVAL;
        values[i]=((n+d-1)/d)*UINT64_C(512);
        if(i&&values[i]<=values[i-1])return -EINVAL;
    }
    memcpy(out,values,p->unique_count*sizeof values[0]);return 0;
}
struct reader {const unsigned char *p;size_t n,pos;};
static void white(struct reader *r){
    while(r->pos<r->n){
        const unsigned char c=r->p[r->pos];
        if(c!=' '&&c!='\t'&&c!='\r'&&c!='\n')break;
        ++r->pos;
    }
}
static int take(struct reader *r,const char *literal){
    white(r);
    const size_t n=strlen(literal);
    if(n>r->n-r->pos||memcmp(r->p+r->pos,literal,n))return -EINVAL;
    r->pos+=n;return 0;
}
static int decimal(struct reader *r,uint64_t *out){
    white(r);uint64_t v=0;size_t at=r->pos;
    if(at==r->n||r->p[at]<'0'||r->p[at]>'9')return -EINVAL;
    if(r->p[at]=='0'&&at+1<r->n&&r->p[at+1]>='0'&&r->p[at+1]<='9')return -EINVAL;
    while(at<r->n&&r->p[at]>='0'&&r->p[at]<='9'){
        const uint64_t digit=(uint64_t)(r->p[at++]-'0');
        if(v>(UINT64_MAX-digit)/UINT64_C(10))return -ERANGE;
        v=v*UINT64_C(10)+digit;
    }
    r->pos=at;*out=v;return 0;
}
int rvl_batch_pts(const unsigned char *s,size_t n,const struct rvl_batch_plan *p,uint64_t out[RVL_BATCH_MAX_TIMES]){
    uint64_t want[RVL_BATCH_MAX_TIMES];
    if(!s||!out||n>4096||rvl_batch_cfr24_targets(p,want)<0)return -EINVAL;
    struct reader r={.p=s,.n=n};
    if(take(&r,"{")<0||take(&r,"\"time_base\"")<0||take(&r,":")<0||
       take(&r,"\"1/12288\"")<0||take(&r,",")<0||take(&r,"\"pts\"")<0||take(&r,":")<0||take(&r,"[")<0)return -EINVAL;
    for(unsigned i=0;i<p->unique_count;i++){
        uint64_t v=0;
        if((i&&take(&r,",")<0)||decimal(&r,&v)<0||v!=want[i])return -EINVAL;
    }
    if(take(&r,"]")<0||take(&r,"}")<0)return -EINVAL;
    white(&r);if(r.pos!=r.n)return -EINVAL;
    memcpy(out,want,p->unique_count*sizeof want[0]);return 0;
}
