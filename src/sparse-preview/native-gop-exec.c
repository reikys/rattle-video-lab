#define _GNU_SOURCE
#include "native-gop-exec.h"
#include <errno.h>
#include <stdint.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <unistd.h>
static int cap(int type,rlim_t limit)
{
    struct rlimit r;
    if(getrlimit(type,&r)<0)return -1;
    if(limit<r.rlim_max)r.rlim_max=limit;
    if(r.rlim_cur>r.rlim_max)r.rlim_cur=r.rlim_max;
    return setrlimit(type,&r);
}
static int set(const char *key,const char *value,size_t cap0,char *buf,size_t len)
{
    if(!memchr(value,0,cap0) || !*value)return -EINVAL;
    const int rc=snprintf(buf,len,"%s=%s",key,value);
    return (rc<0||(size_t)rc>=len)?-ERANGE:0;
}
int rvl_gop_exec(const struct rvl_gop_launch *o)
{
    if(!o||!o->core_path||o->core_path[0]!='/'||!o->values||
       (o->dual!=0&&o->dual!=1)||(o->left!=0&&o->left!=1)||
       (o->cfr_skip!=0&&o->cfr_skip!=1)||o->threads<1||o->threads>4)return -EINVAL;
    const int fd[4]={o->input,o->high,o->trace,o->low};
    if(o->cfr_skip){
        const int status=o->control>=10?fcntl(o->control,F_GETFD):-1;
        if(status<0 || !(status&FD_CLOEXEC))return -EBADF;
        for(int j=0;j<(o->dual?4:3);j++)if(fd[j]==o->control)return -EINVAL;
    }
    for(int i=0;i<(o->dual?4:3);i++){
        const int flags=fd[i]>=10?fcntl(fd[i],F_GETFD):-1;
        if(flags<0 || !(flags&FD_CLOEXEC))return -EBADF;
        for(int j=0;j<i;j++)if(fd[i]==fd[j])return -EINVAL;
    }
    char ticks[sizeof(o->values->ticks)+50],anchors[sizeof(o->values->anchors)+50],
         slots[sizeof(o->values->output_slots)+50],tb[sizeof(o->values->time_base)+50],threads[32];
    if(set("RVL_PREVIEW_TICKS",o->values->ticks,sizeof(o->values->ticks),ticks,sizeof ticks)<0||
       set("RVL_PREVIEW_ANCHORS",o->values->anchors,sizeof(o->values->anchors),anchors,sizeof anchors)<0||
       set("RVL_SLOT_ORDER",o->values->output_slots,sizeof(o->values->output_slots),slots,sizeof slots)<0||
       set("RVL_PREVIEW_TIMEBASE",o->values->time_base,sizeof(o->values->time_base),tb,sizeof tb)<0)
        return -EINVAL;
    const int d=snprintf(threads,sizeof threads,"RVL_DECODE_THREADS=%u",o->threads);
    if(d<0||(size_t)d>=sizeof threads)return -EOVERFLOW;
    char *env[]={
        "LC_ALL=C","RVL_INPUT=/proc/self/fd/3","RVL_ALLOW_DUAL_4K=1","RVL_MAX_FRAMES=600",
        "RVL_PREVIEW_TRACE=1","RVL_DECODE_THREAD_MODE=hybrid",
        o->left?"RVL_PREVIEW_CHROMA=left":"RVL_PREVIEW_CHROMA=center",
        o->dual?"RVL_PREVIEW_OUTPUT=dual":"RVL_PREVIEW_OUTPUT=1080",
        ticks,anchors,slots,tb,threads,o->cfr_skip?"RVL_CFR24_ACTIVE=1":NULL,NULL};
    if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)||cap(RLIMIT_AS,UINT64_C(2147483648))||
       cap(RLIMIT_FSIZE,UINT64_C(134217728))||cap(RLIMIT_CPU,95)||
       cap(RLIMIT_CORE,0)||cap(RLIMIT_NOFILE,64))return -errno;
    if(dup2(o->input,3)<0||dup2(o->high,1)<0||dup2(o->trace,2)<0||
       (o->dual&&dup2(o->low,4)<0))return -errno;
    if(!o->dual)(void)close(4);
    (void)close(0);
    const unsigned first_closed=o->cfr_skip?6U:5U;
    if(o->cfr_skip&&dup2(o->control,5)<0)return -errno;
    if(syscall(SYS_close_range,first_closed,~0U,0U)<0)return -errno;
    char *argv[]={(char *)o->core_path,NULL};
    execve(o->core_path,argv,env);
    return -errno;
}
