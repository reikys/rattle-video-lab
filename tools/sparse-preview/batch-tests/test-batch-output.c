#define _GNU_SOURCE
#include "batch-output.h"
#include "batch-pts.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define T(x) do{if(!(x)){fprintf(stderr,"Test failed: %s line %d errno %d\n",#x,__LINE__,errno);exit(1);}}while(0)
static void same(int dir,const char *name,const char *want){
 char buf[300];int fd=openat(dir,name,O_RDONLY|O_CLOEXEC);T(fd>=0);
 const ssize_t len=read(fd,buf,sizeof buf);T(len>=0&&(size_t)len==strlen(want));T(!memcmp(buf,want,(size_t)len));T(!close(fd));
}
int main(void){
 struct rvl_batch_plan p;uint64_t pts[RVL_BATCH_MAX_TIMES];
 const char m[]="first\t0,1/24\nsecond\t1/24,2/24";
 T(!rvl_batch_parse((const unsigned char *)m,sizeof m-1,&p));T(!rvl_batch_cfr24_targets(&p,pts));
 char stage[]="/tmp/rvl-batch-stage-XXXXXX", input[]="/tmp/rvl-batch-union-XXXXXX";
 int f=mkstemp(input);T(f>=0);T(!unlink(input));T(write(f,"aaBBcc",6)==6);
 T(mkdtemp(stage)!=NULL);int d=open(stage,O_DIRECTORY|O_CLOEXEC);T(d>=0);
 volatile sig_atomic_t stop=1;
 T(rvl_batch_scatter(d,f,&p,pts,2,&stop)==-ECANCELED);
 T(faccessat(d,"first",F_OK,0)<0&&errno==ENOENT);
 stop=0; T(rvl_batch_scatter(d,f,&p,pts,3,&stop)<0);
 T(faccessat(d,"first",F_OK,0)<0&&errno==ENOENT);
 T(rvl_batch_scatter(d,f,&p,pts,2,&stop)==0);
 same(d,"first/out.1080","aaBB");same(d,"second/out.1080","BBcc");
 same(d,"first/pts.json","{\"time_base\":\"1/12288\",\"pts\":[0,512]}\n");
 same(d,"second/pts.json","{\"time_base\":\"1/12288\",\"pts\":[512,1024]}\n");
 T(rvl_batch_scatter(d,f,&p,pts,2,&stop)==-EEXIST);same(d,"first/out.1080","aaBB");
 T(!unlinkat(d,"first/out.1080",0));T(!unlinkat(d,"first/pts.json",0));T(!unlinkat(d,"first",AT_REMOVEDIR));
 T(!unlinkat(d,"second/out.1080",0));T(!unlinkat(d,"second/pts.json",0));T(!unlinkat(d,"second",AT_REMOVEDIR));
 T(!close(f));T(!close(d));T(!rmdir(stage));puts("batch output tests passed");
}
