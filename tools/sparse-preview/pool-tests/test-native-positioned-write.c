#define _POSIX_C_SOURCE 200809L
#include "native-positioned-write.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
enum { N=65536, W=4 };
struct job { int fd; unsigned id; };
static void *writer(void *arg)
{
    const struct job *j=arg;
    unsigned char a[N];
    memset(a,(int)(j->id+1),sizeof a);
    assert(!rvl_pwrite_exact_at(j->fd,a,sizeof a,(uint64_t)j->id*sizeof a));
    return NULL;
}
int main(void)
{
    char f[]="/tmp/rvl-output-slot-XXXXXX";int fd=mkstemp(f);assert(fd>=0);
    unlink(f);
    assert(!ftruncate(fd,N*W));
    pthread_t p[W];struct job j[W];
    for(unsigned i=0;i<W;i++){j[i]=(struct job){fd,W-1-i};assert(!pthread_create(&p[i],NULL,writer,&j[i]));}
    for(unsigned i=0;i<W;i++)assert(!pthread_join(p[i],NULL));
    assert(!fdatasync(fd));
    unsigned char b[N];
    for(unsigned i=0;i<W;i++){
        assert(pread(fd,b,sizeof b,(off_t)(i*sizeof b))==(ssize_t)sizeof b);
        for(size_t k=0;k<sizeof b;k++)assert(b[k]==i+1);
    }
    assert(rvl_pwrite_exact_at(fd,b,2,INT64_MAX)==-EINVAL);
    assert(rvl_pwrite_exact_at(fd,NULL,1,0)==-EINVAL);
    assert(lseek(fd,0,SEEK_CUR)==0);
    close(fd);
    assert(rvl_pwrite_exact_at(fd,b,1,0)==-EBADF);
    puts("parallel exact disjoint output, offset bounds, syscall failure passed");
    return 0;
}
