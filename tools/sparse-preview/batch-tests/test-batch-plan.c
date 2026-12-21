#include "batch-plan.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if(!(x)){fprintf(stderr,"Test failed: %s at line %d\n",#x,__LINE__); exit(1);} } while(0)
static int parse(const char *text,struct rvl_batch_plan *p){return rvl_batch_parse((const unsigned char *)text,strlen(text),p);}
static void bad(const char *text){
  struct rvl_batch_plan out, before;
  memset(&out,0xa5,sizeof out);memcpy(&before,&out,sizeof out);
  CHECK(parse(text,&out)<0);CHECK(memcmp(&out,&before,sizeof out)==0);
}
int main(void){
  struct rvl_batch_plan p;
  CHECK(parse("agent-a\t0/2,2/4,1\nagent-b\t1/2,4/4,3/2\n",&p)==0);
  CHECK(p.count==2&&p.unique_count==4);
  CHECK(!strcmp(p.job[0].name,"agent-a")&&!strcmp(p.job[1].name,"agent-b"));
  CHECK(p.job[0].count==3&&p.job[0].slot[0]==0&&p.job[0].slot[1]==1&&p.job[0].slot[2]==2);
  CHECK(p.job[1].count==3&&p.job[1].slot[0]==1&&p.job[1].slot[1]==2&&p.job[1].slot[2]==3);
  char t[RVL_BATCH_TIMES_TEXT];CHECK(rvl_batch_times(&p,t,sizeof t)==0);CHECK(!strcmp(t,"0/1,1/2,1/1,3/2"));
  CHECK(rvl_batch_times(&p,t,4)==-ENOSPC);
  CHECK(parse("a\t4294967293/4294967294,4294967294/4294967295\nb\t4294967295/1",&p)==0);
  CHECK(rvl_batch_times(&p,t,sizeof t)==0);
  CHECK(!strcmp(t,"4294967293/4294967294,4294967294/4294967295,4294967295/1"));
  const char *const invalid[]={"","a\t","a\t1/0","a\t1,","a\t2/4,1/2","a\t2,1","../a\t1","a/b\t1","a\tNaN","a\t1e3","a\t-1",
    "a\t1\na\t2","a\t4294967296","a\t1/4294967296","a 1","a\t1/2/3","-a\t1","a\t1\n\n","a\t1\r\n","a\t\t1",
    "a\t1\nb\t2\nc\t3\nd\t4\ne\t5\nf\t6\ng\t7\nh\t8\ni\t9"};
  for(size_t i=0;i<sizeof invalid/sizeof invalid[0];++i)bad(invalid[i]);
  unsigned char with_nul[]={'a','\t','1','\0','\n'};
  CHECK(rvl_batch_parse(with_nul,sizeof with_nul,&p)<0);
  unsigned char too_long[RVL_BATCH_MAX_MANIFEST+1]={0};
  CHECK(rvl_batch_parse(too_long,sizeof too_long,&p)<0);
  char manifest[256]="a\t";
  for(unsigned i=0;i<32;i++){char n[16];snprintf(n,sizeof n,"%s%u",i?",":"",i);strcat(manifest,n);}
  strcat(manifest,"\nb\t31"); CHECK(parse(manifest,&p)==0&&p.unique_count==32&&p.job[1].slot[0]==31);
  strcat(manifest,",32");bad(manifest);
  puts("batch plan tests passed");
}
