#include "sps-progressive.h"

struct reader { const uint8_t *bytes; size_t n,at; unsigned bit,zero,out; };
static int take_bit(struct reader *r)
{
    if(!r->bit){
        if(r->at==r->n)return -1;
        unsigned b=r->bytes[r->at++];
        if(r->zero>=2 && b==3){
            if(r->at==r->n || r->bytes[r->at]>3)return -1;
            r->zero=0;
            b=r->bytes[r->at++];
        }
        r->zero=b?0:r->zero+1;
        r->out=b;
        r->bit=8;
    }
    return (int)((r->out>>--r->bit)&1u);
}
static int take_ue(struct reader *r,unsigned *value)
{
    unsigned z=0,u=0;
    int b;
    while((b=take_bit(r))==0){
        if(++z>16)return 0; /* Narrow supported SPS keywords only. */
    }
    if(b<0)return 0;
    for(unsigned i=0;i<z;i++){
        if((b=take_bit(r))<0)return 0;
        u=(u<<1)|(unsigned)b;
    }
    *value=((1u<<z)-1u)+u;
    return 1;
}
static int read_u8(struct reader *r,unsigned *v)
{
    *v=0;
    for(unsigned i=0;i<8;i++){
        const int bit=take_bit(r);if(bit<0)return 0;
        *v=(*v<<1)|(unsigned)bit;
    }
    return 1;
}
static int allow_sps(const uint8_t *p,size_t n,unsigned *sps_id)
{
    if(n<4 || n>1024 || (p[0]&159u)!=7u)return 0;
    struct reader r={.bytes=p+1,.n=n-1};
    unsigned prof,cons,level,v;
    if(!read_u8(&r,&prof)||!read_u8(&r,&cons)||!read_u8(&r,&level)||
       (cons&3u)||!level||!take_ue(&r,&v)||v>31)return 0;
    /* Only Main profile carriage is admitted by this experiment. */
    if(prof!=77)return 0;
    *sps_id=v;
    if(!take_ue(&r,&v)||v>12||!take_ue(&r,&v))return 0;
    if(v==0){if(!take_ue(&r,&v)||v>12)return 0;}
    else if(v!=2)return 0; /* refuse extra POC modes, don't guess */
    if(!take_ue(&r,&v)||v>16||take_bit(&r)!=0||
       !take_ue(&r,&v)||v!=239||!take_ue(&r,&v)||v!=134)return 0;
    return take_bit(&r)==1; /* decoded frame, not fields/MBAFF */
}
int rvl_avcc_progressive_single_sps(const uint8_t *p,size_t n,unsigned *pps_id)
{
    if(!p||!pps_id||n<8||p[0]!=1||p[1]!=77||(p[4]&252u)!=252u||p[5]!=225u)return 0;
    const size_t s=((size_t)p[6]<<8)|p[7];
    unsigned sid,pid,link,groups;
    if(s<4||s>n-8||p[9]!=p[1]||p[10]!=p[2]||p[11]!=p[3]||
       !allow_sps(p+8,s,&sid)||n-8-s<4)return 0;
    const size_t i=8+s;
    const size_t len=((size_t)p[i+1]<<8)|p[i+2];
    if(p[i]!=1||len<2||len!=n-i-3||(p[i+3]&159u)!=8u)return 0;
    struct reader r={.bytes=p+i+4,.n=len-1};
    if(!take_ue(&r,&pid)||pid>255||!take_ue(&r,&link)||link!=sid||
       take_bit(&r)<0||take_bit(&r)<0||!take_ue(&r,&groups)||groups)return 0;
    *pps_id=pid;
    return 1;
}
int rvl_single_slice_binding(const uint8_t *payload,size_t n,unsigned pps_id)
{
    struct reader r={.bytes=payload,.n=n};
    unsigned first,type,binding;
    return n&&take_ue(&r,&first)&&!first&&take_ue(&r,&type)&&type<=9&&
        take_ue(&r,&binding)&&binding==pps_id;
}
