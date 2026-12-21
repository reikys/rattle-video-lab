#include "batch-plan.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static int id_first(unsigned char c){
    return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9');
}
static int id_char(unsigned char c){return id_first(c)||c=='_'||c=='-';}
static int get_uint(const unsigned char *s,size_t end,size_t *pos,uint32_t *out){
    size_t at=*pos;uint32_t value=0;
    if(at==end||s[at]<'0'||s[at]>'9')return -EINVAL;
    do {
        const uint32_t digit=(uint32_t)(s[at++]-'0');
        if(value>(UINT32_MAX-digit)/UINT32_C(10))return -ERANGE;
        value=value*UINT32_C(10)+digit;
    } while(at<end&&s[at]>='0'&&s[at]<='9');
    *pos=at;*out=value;return 0;
}
static uint32_t gcd(uint32_t a,uint32_t b){while(b){const uint32_t r=a%b;a=b;b=r;}return a;}
static int time_order(struct rvl_batch_time a,struct rvl_batch_time b){
    const uint64_t left=(uint64_t)a.num*b.den,right=(uint64_t)b.num*a.den;
    return (left>right)-(left<right);
}
static int take_time(const unsigned char *s,size_t end,size_t *at,struct rvl_batch_time *t){
    int rc=get_uint(s,end,at,&t->num);
    if(rc<0)return rc;
    t->den=1;
    if(*at<end&&s[*at]=='/'){
        ++*at;
        if((rc=get_uint(s,end,at,&t->den))<0)return rc;
        if(!t->den)return -EINVAL;
    }
    const uint32_t g=gcd(t->num,t->den);
    t->num/=g;t->den/=g;return 0;
}
static int insert(struct rvl_batch_plan *p,struct rvl_batch_time t){
    unsigned i=0;
    while(i<p->unique_count&&time_order(p->unique[i],t)<0)++i;
    if(i<p->unique_count&&time_order(p->unique[i],t)==0)return 0;
    if(p->unique_count==RVL_BATCH_MAX_TIMES)return -E2BIG;
    if(i<p->unique_count)
        memmove(&p->unique[i+1],&p->unique[i],(p->unique_count-i)*sizeof p->unique[0]);
    p->unique[i]=t;++p->unique_count;return 0;
}
int rvl_batch_parse(const unsigned char *s,size_t size,struct rvl_batch_plan *out){
    struct rvl_batch_plan p={0};
    struct rvl_batch_time requests[RVL_BATCH_MAX_JOBS][RVL_BATCH_MAX_TIMES];
    if(!s||!out||!size)return -EINVAL;
    if(size>RVL_BATCH_MAX_MANIFEST)return -E2BIG;
    for(size_t at=0;at<size;){
        if(p.count==RVL_BATCH_MAX_JOBS)return -E2BIG;
        const size_t begin=at;
        if(!id_first(s[at]))return -EINVAL;
        while(at<size&&id_char(s[at]))++at;
        if(at==size||s[at]!='\t'||at-begin>RVL_BATCH_NAME_MAX)return -EINVAL;
        struct rvl_batch_job *j=&p.job[p.count];
        memcpy(j->name,s+begin,at-begin);
        for(unsigned i=0;i<p.count;i++)if(!strcmp(p.job[i].name,j->name))return -EINVAL;
        ++at;
        size_t end=at;
        while(end<size&&s[end]!='\n')++end;
        for(;;){
            if(j->count==RVL_BATCH_MAX_TIMES)return -E2BIG;
            struct rvl_batch_time now;
            int rc=take_time(s,end,&at,&now);
            if(rc<0)return rc;
            if(j->count&&time_order(requests[p.count][j->count-1],now)>=0)return -EINVAL;
            if((rc=insert(&p,now))<0)return rc;
            requests[p.count][j->count++]=now;
            if(at==end)break;
            if(s[at++]!=',')return -EINVAL;
        }
        ++p.count;
        if(at<size)++at;
    }
    for(unsigned i=0;i<p.count;i++){
        for(unsigned j=0,k=0;j<p.job[i].count;j++){
            while(k<p.unique_count&&time_order(p.unique[k],requests[i][j])<0)++k;
            if(k==p.unique_count||time_order(p.unique[k],requests[i][j])!=0)return -EINVAL;
            p.job[i].slot[j]=(uint8_t)k;
        }
    }
    *out=p;return 0;
}
int rvl_batch_times(const struct rvl_batch_plan *p,char *out,size_t cap){
    if(!p||!out||!p->unique_count||p->unique_count>RVL_BATCH_MAX_TIMES)return -EINVAL;
    char tmp[RVL_BATCH_TIMES_TEXT];size_t at=0;
    for(unsigned i=0;i<p->unique_count;i++){
        if(!p->unique[i].den)return -EINVAL;
        const int rc=snprintf(tmp+at,sizeof tmp-at,"%s%"PRIu32"/%"PRIu32,
                              i?",":"",p->unique[i].num,p->unique[i].den);
        if(rc<0||(size_t)rc>=sizeof tmp-at)return -ENOSPC;
        at+=(size_t)rc;
    }
    if(cap<=at)return -ENOSPC;
    memcpy(out,tmp,at+1);return 0;
}
