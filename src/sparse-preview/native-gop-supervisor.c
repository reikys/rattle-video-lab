#define _POSIX_C_SOURCE 200809L
#include "native-gop-supervisor.h"
#include <errno.h>
#include <sys/prctl.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <stdint.h>
#include <unistd.h>
#include <signal.h>

#ifndef RVL_POOL_CHILD_BUDGET_MS
#define RVL_POOL_CHILD_BUDGET_MS 90000
#endif
static int64_t ticks_ms(void)
{
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)<0)return -1;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}

static void terminate_owned(pid_t pids[4],unsigned width)
{
    for(unsigned i=0;i<width;i++)if(pids[i]>0)(void)kill(pids[i],SIGKILL);
    for(unsigned i=0;i<width;i++)if(pids[i]>0){
        int status;
        while(waitpid(pids[i],&status,0)<0 && errno==EINTR){}
    }
}
int64_t rvl_gop_deadline(void)
{
    const int64_t now=ticks_ms();
    if(now<0||now>INT64_MAX-RVL_POOL_CHILD_BUDGET_MS)return -1;
    return now+RVL_POOL_CHILD_BUDGET_MS;
}
int rvl_run_bounded_jobs_until(size_t count,unsigned width,rvl_single_job runner,void *context,
                              volatile const sig_atomic_t *cancelled,int64_t deadline)
{
    if(!count||count>32||!width||width>4||!runner)return -EINVAL;
    if(deadline<0)return -EINVAL;
    const pid_t parent=getpid();
    pid_t pids[4]={0};
    size_t next=0,done=0;
    int result=0;
    while(done<count){
        const int64_t now=ticks_ms();
        if(now<0){result=-errno;break;}
        if(now>=deadline){result=-ETIMEDOUT;break;}
        if(cancelled&&*cancelled){result=-ECANCELED;break;}
        int advanced=0;
        for(unsigned i=0;i<width;i++)if(pids[i]>0){
            int status;
            const pid_t id=waitpid(pids[i],&status,WNOHANG);
            if(id<0){
                if(errno==EINTR)continue;
                result=-errno;
                if(errno==ECHILD)pids[i]=0;
                break;
            }
            if(!id)continue;
            pids[i]=0;
            if(!WIFEXITED(status)){result=-EIO;continue;}
            const int code=WEXITSTATUS(status);
            if(code){
                const int error=code==78?-EFBIG:code==79?-ETIMEDOUT:code==RVL_JOB_CFR_DECLINE?-ENODATA:-EIO;
                /* An observed generic fatal result wins over an observed
                 * semantic decline in the same polling sweep. */
                if(!result||result==-ENODATA)result=error;
                continue;
            }
            done++;
            advanced=1;
        }
        if(cancelled&&*cancelled)result=-ECANCELED;
        if(result || done==count)break;
        for(unsigned i=0;i<width && next<count;i++)if(pids[i]==0){
            if(cancelled&&*cancelled){result=-ECANCELED;break;}
            const size_t job=next;
            pid_t id=fork();
            if(id==0){
                if(prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(127);
                const int code=runner(job,context);
                _exit(code==-EFBIG?78:code==-ETIMEDOUT?79:code==RVL_JOB_CFR_DECLINE?RVL_JOB_CFR_DECLINE:code?1:0);
            }
            if(id<0){result=-errno;break;}
            pids[i]=id;
            next++;
            advanced=1;
        }
        if(result)break;
        if(!advanced){
            const struct timespec interval={0,2000000};
            nanosleep(&interval,NULL);
        }
    }
    if(result)terminate_owned(pids,width);
    return result;
}

int rvl_run_bounded_jobs(size_t count,unsigned width,rvl_single_job runner,void *data,
                         volatile const sig_atomic_t *cancelled)
{
    return rvl_run_bounded_jobs_until(count,width,runner,data,cancelled,rvl_gop_deadline());
}
