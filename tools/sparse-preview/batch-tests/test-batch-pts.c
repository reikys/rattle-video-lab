#include "batch-pts.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REQUIRE(x) do{if(!(x)){fprintf(stderr,"Test failed: %s line %d\n",#x,__LINE__);exit(1);}}while(0)
static int rd(const char *s,const struct rvl_batch_plan *p,uint64_t *q){return rvl_batch_pts((const unsigned char *)s,strlen(s),p,q);}
int main(void){
    uint64_t out[RVL_BATCH_MAX_TIMES]={0};
    struct rvl_batch_plan p;
    const char man[]="a\t0,1/3,49/24\nb\t1/3,3";
    REQUIRE(rvl_batch_parse((const unsigned char *)man,sizeof man-1,&p)==0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4096,25088,36864]}\n",&p,out)==0);
    REQUIRE(out[0]==0&&out[1]==4096&&out[2]==25088&&out[3]==36864);
    REQUIRE(rd("{\"time_base\" : \"1/12288\", \"pts\" : [0, 4096, 25088, 36864]} \r\n",&p,out)==0);
    REQUIRE(rd("{\"time_base\":\"1/24\",\"pts\":[0,4096,25088,36864]}",&p,out)<0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4097,25088,36864]}",&p,out)<0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4096,25088]}",&p,out)<0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4096,25088,36864,38000]}",&p,out)<0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4096,25088,18446744073709551616]}",&p,out)<0);
    REQUIRE(rd("{\"time_base\":\"1/12288\",\"pts\":[0,4096,25088,36864]}x",&p,out)<0);
    const char aliases[]="a\t1/25\nb\t1/26";
    REQUIRE(rvl_batch_parse((const unsigned char *)aliases,sizeof aliases-1,&p)==0);
    REQUIRE(rvl_batch_cfr24_targets(&p,out)<0);
    puts("batch CFR24 PTS tests passed");
}
