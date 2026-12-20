#define _POSIX_C_SOURCE 200809L
#include "native-gop-supervisor.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <stdbool.h>
#include <sys/wait.h>
#include <unistd.h>
static int tiny(size_t k,void *ctx)
{
    int *data=ctx;unsigned char tag=(unsigned char)k;
    if(data[1]>=0 && k==(size_t)data[1])return -1;
    return write(data[0],&tag,1)==1?0:-1;
}
int main(void)
{
    int f[2];assert(!pipe(f));int ctx[]={f[1],-1};volatile sig_atomic_t flag=0;
    assert(!rvl_run_bounded_jobs(13,4,tiny,ctx,&flag));
    close(f[1]);bool have[13]={false};unsigned char q;int seen=0;
    while(read(f[0],&q,1)==1){assert(q<13&&!have[q]);have[q]=1;seen++;}
    assert(seen==13);close(f[0]);
    assert(!pipe(f));ctx[0]=f[1];ctx[1]=2;
    assert(rvl_run_bounded_jobs(13,4,tiny,ctx,&flag)==-EIO);
    assert(waitpid(-1,NULL,WNOHANG)<0&&errno==ECHILD);
    close(f[0]);close(f[1]);
    flag=1;assert(rvl_run_bounded_jobs(13,4,tiny,ctx,&flag)==-ECANCELED);
    puts("bounded process dispatch, exit failure, cancellation and owned-child cleanup passed");
    return 0;
}
