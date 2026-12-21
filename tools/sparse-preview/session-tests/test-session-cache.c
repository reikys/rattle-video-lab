#define _POSIX_C_SOURCE 200809L
#include "session-cache.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <string.h>
#include <unistd.h>
#define REQUIRE(e) do { if(!(e)){fprintf(stderr,"line %d: %s\n",__LINE__,#e);exit(1);} }while(0)
static int anon(void){
    char path[]="./.cache-fixture-XXXXXX";
    int fd=mkstemp(path);REQUIRE(fd>=0);REQUIRE(unlink(path)==0);return fd;
}
static void putframe(int fd,unsigned slot,unsigned char value){
    unsigned char *buf=malloc(RVL_SESSION_FRAME_BYTES);REQUIRE(buf!=NULL);
    memset(buf,value,RVL_SESSION_FRAME_BYTES);
    REQUIRE(pwrite(fd,buf,RVL_SESSION_FRAME_BYTES,(off_t)slot*RVL_SESSION_FRAME_BYTES)==RVL_SESSION_FRAME_BYTES);
    free(buf);
}
static void verifyframe(int fd,unsigned slot,unsigned char value){
    unsigned char *buf=malloc(RVL_SESSION_FRAME_BYTES);REQUIRE(buf!=NULL);
    REQUIRE(pread(fd,buf,RVL_SESSION_FRAME_BYTES,(off_t)slot*RVL_SESSION_FRAME_BYTES)==RVL_SESSION_FRAME_BYTES);
    for(unsigned i=0;i<RVL_SESSION_FRAME_BYTES;i++)REQUIRE(buf[i]==value);
    free(buf);
}
static off_t size(int fd){struct stat s;REQUIRE(fstat(fd,&s)==0);return s.st_size;}
int main(void){
    struct rvl_session_cache cache={0};
    const int c=anon(),f=anon(),z=anon(),g=anon(),o=anon(); size_t idx=999;
    const uint64_t set1[]={4096,23552}, early[]={512}, fresh[]={32768}, mixed[]={512,4096,23552};
    const uint64_t duplicate[]={4096,23552}, alias[]={4096,65536}, not_exact[]={32769}, not_sorted[]={4096,512};
    volatile sig_atomic_t cancelled=1;
    REQUIRE(rvl_session_cache_init(&cache,c,0)==-EINVAL);
    REQUIRE(rvl_session_cache_init(&cache,c,RVL_SESSION_MAX_FRAMES+1)==-EINVAL);
    REQUIRE(rvl_session_cache_init(&cache,c,3)==0);
    REQUIRE(rvl_session_cache_lookup(&cache,512,&idx)==-ENOENT && idx==999);
    putframe(f,0,12);putframe(f,1,34);
    REQUIRE(rvl_session_cache_commit(&cache,f,set1,2,&cancelled)==-ECANCELED && cache.count==0 && size(c)==0);
    REQUIRE(rvl_session_cache_commit(&cache,f,set1,2,NULL)==0 && cache.count==2);
    REQUIRE(rvl_session_cache_lookup(&cache,4096,&idx)==0 && idx==0);
    REQUIRE(rvl_session_cache_lookup(&cache,23552,&idx)==0 && idx==1);
    REQUIRE(rvl_session_cache_commit(&cache,z,early,1,NULL)==-EMSGSIZE && cache.count==2);
    REQUIRE(rvl_session_cache_commit(&cache,c,alias,2,NULL)==-EINVAL && cache.count==2);
    REQUIRE(rvl_session_cache_commit(&cache,f,duplicate,1,NULL)==-EEXIST && cache.count==2);
    REQUIRE(rvl_session_cache_commit(&cache,f,not_exact,1,NULL)==-EINVAL && cache.count==2);
    REQUIRE(rvl_session_cache_emit(&cache,o,mixed,3,NULL)==-ENOENT && size(o)==0);
    putframe(g,0,56);
    REQUIRE(rvl_session_cache_commit(&cache,g,early,1,NULL)==0 && cache.count==3);
    REQUIRE(rvl_session_cache_commit(&cache,g,fresh,1,NULL)==-ENOSPC && cache.count==3);
    REQUIRE(rvl_session_cache_emit(&cache,o,not_sorted,2,NULL)==-EINVAL && size(o)==0);
    REQUIRE(rvl_session_cache_emit(&cache,o,mixed,3,&cancelled)==-ECANCELED && size(o)==0);
    REQUIRE(rvl_session_cache_emit(&cache,o,mixed,3,NULL)==0 && size(o)==3*(off_t)RVL_SESSION_FRAME_BYTES);
    verifyframe(o,0,56);verifyframe(o,1,12);verifyframe(o,2,34);
    REQUIRE(rvl_session_cache_emit(&cache,o,mixed,3,NULL)==-EEXIST);
    for(int fd=0;fd<5;fd++)close((int[]){c,f,z,g,o}[fd]);
    puts("session frame cache exactness, bounds and failure isolation pass");
    return 0;
}
