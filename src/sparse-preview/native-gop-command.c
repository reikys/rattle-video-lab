#define _GNU_SOURCE
#include "native-gop-command.h"
#ifdef RVL_REUSE_GROUPS
#include "native-gop-coalesce.h"
#endif
#include "native-gop-exec.h"
#include "native-gop-index.h"
#include "native-gop-results.h"
#include "native-gop-supervisor.h"
#include "native-gop-times.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/random.h>
#include <sys/syscall.h>
#include <limits.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include <string.h>
#include <time.h>

enum { TRACE_MAX=131072 };
static int temporary(int dir)
{
    int fd=openat(dir,".",O_TMPFILE|O_RDWR|O_CLOEXEC,0600);
    if(fd<0&&(errno==EOPNOTSUPP||errno==EINVAL||errno==ENOSYS)){
        for(unsigned i=0;i<16;i++){
            uint64_t entropy;
            ssize_t r=getrandom(&entropy,sizeof entropy,0);
            if(r!=(ssize_t)sizeof entropy){if(r>=0)errno=EIO;return -1;}
            char name[40];
            const int n=snprintf(name,sizeof name,".rvl-tmp-%016"PRIx64,entropy);
            if(n<0||(size_t)n>=sizeof name){errno=EOVERFLOW;return -1;}
            fd=openat(dir,name,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
            if(fd>=0){
                if(unlinkat(dir,name,0)<0){const int e=errno;close(fd);errno=e;return -1;}
                break;
            }
            if(errno!=EEXIST)return -1;
        }
    }
    if(fd<0)return -1;
    int high=fcntl(fd,F_DUPFD_CLOEXEC,10);
    const int e=errno;
    close(fd);
    errno=e;
    return high;
}
static int limit(int kind,rlim_t v)
{
    struct rlimit r;
    if(getrlimit(kind,&r)<0)return -1;
    if(v<r.rlim_max)r.rlim_max=v;
    if(r.rlim_cur>r.rlim_max)r.rlim_cur=r.rlim_max;
    return setrlimit(kind,&r);
}
struct scan { const char *program;int input,output,want_cfr24; };
static int do_scan(size_t k,void *ctx)
{
    if(k)return -EINVAL;
    const struct scan *s=ctx;
    if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)||limit(RLIMIT_AS,UINT64_C(2147483648))||
       limit(RLIMIT_FSIZE,RVL_INDEX_MAX_BYTES)||limit(RLIMIT_CPU,95)||limit(RLIMIT_CORE,0)||
       limit(RLIMIT_NOFILE,64)||dup2(s->input,3)<0||dup2(s->output,1)<0)return -errno;
    int dev=open("/dev/null",O_WRONLY|O_CLOEXEC);
    if(dev<0 || dup2(dev,2)<0)return -errno;
    if(dev!=2)close(dev);
    (void)close(0);(void)close(4);
    if(syscall(SYS_close_range,5U,~0U,0U)<0)return -errno;
    char *cmd[]={(char *)s->program,NULL};
    char *env[]={"LC_ALL=C","RVL_INPUT=/proc/self/fd/3","RVL_ALLOW_DUAL_4K=1",
        "RVL_DECODE_THREADS=1","RVL_MAX_FRAMES=600",
        s->want_cfr24 ? "RVL_INDEX_CFR24=1" : NULL, NULL};
    execve(s->program,cmd,env);
    return -errno;
}
static int file_bytes(int fd,char **data,size_t cap,size_t *size)
{
    struct stat s;
    if(fstat(fd,&s)<0||s.st_size<=0||(uint64_t)s.st_size>cap)return -EIO;
    size_t n=(size_t)s.st_size;
    char *p=malloc(n+1);if(!p)return -ENOMEM;
    size_t at=0;
    while(at<n){
        ssize_t k=pread(fd,p+at,n-at,(off_t)at);
        if(k<0&&errno==EINTR)continue;
        if(k<=0){free(p);return -EIO;}
        at+=(size_t)k;
    }
    if(memchr(p,'\0',n)){free(p);return -EINVAL;}
    p[n]='\0';*data=p;*size=n;return 0;
}
struct pool {
    struct rvl_gop_launch work[RVL_PLAN_TARGETS];
    struct rvl_gop_env env[RVL_PLAN_TARGETS];
    size_t jobs;
};
static int store(int fd,const char *buf,size_t n)
{
    while(n){
        const ssize_t r=write(fd,buf,n);
        if(r<0&&errno==EINTR)continue;
        if(r<=0)return r<0?-errno:-EIO;
        buf+=r;n-=(size_t)r;
    }
    return 0;
}
static int worker(size_t k,void *ctx)
{
    const struct pool *p=ctx;
    if(k>=p->jobs)return -EINVAL;
    const struct rvl_gop_launch *launch=&p->work[k];
    int fd[2], control[2]={-1,-1};
    if(pipe2(fd,O_CLOEXEC)<0)return -errno;
    if(launch->cfr_skip && pipe2(control,O_CLOEXEC|O_NONBLOCK)<0){
        const int e=errno;close(fd[0]);close(fd[1]);return -e;
    }
    const pid_t parent=getpid(), child=fork();
    if(child==0){
        close(fd[0]);
        if(prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(127);
        struct rvl_gop_launch own=*launch;
        own.trace=fcntl(fd[1],F_DUPFD_CLOEXEC,10);
        close(fd[1]);
        if(own.trace<0)_exit(127);
        own.control=-1;
        if(launch->cfr_skip){
            close(control[0]);
            own.control=fcntl(control[1],F_DUPFD_CLOEXEC,10);
            close(control[1]);if(own.control<0)_exit(127);
        }
        (void)rvl_gop_exec(&own);
        _exit(127);
    }
    const int fork_errno=errno;
    close(fd[1]);
    if(control[1]>=0)close(control[1]);
    if(child<0){
        close(fd[0]);if(control[0]>=0)close(control[0]);return -fork_errno;
    }
    size_t total=0;
    int rc=0,status=0;
    for(;;){
        char buf[4096];
        const ssize_t n=read(fd[0],buf,sizeof(buf));
        if(n==0)break;
        if(n<0&&errno==EINTR)continue;
        if(n<0){rc=-errno;break;}
        if((size_t)n>TRACE_MAX-total){rc=-EFBIG;break;}
        rc=store(launch->trace,buf,(size_t)n);
        if(rc<0)break;
        total+=(size_t)n;
    }
    close(fd[0]);
    if(rc<0)(void)kill(child,SIGKILL);
    while(waitpid(child,&status,0)<0){
        if(errno==EINTR)continue;
        if(rc>=0)rc=-errno;
        break;
    }
    int semantic=0;
    if(control[0]>=0){
        unsigned char msg[2]={0,0};
        ssize_t bytes;
        do bytes=read(control[0],msg,sizeof(msg));while(bytes<0&&errno==EINTR);
        semantic=bytes==1&&msg[0]==0x43;
        close(control[0]);
    }
    if(rc<0)return rc;
    if(WIFEXITED(status)&&WEXITSTATUS(status)==0)return 0;
    return semantic&&WIFEXITED(status)&&WEXITSTATUS(status)==4?RVL_JOB_CFR_DECLINE:-EIO;
}

static int verify_length(int fd,off_t n)
{
    struct stat t;
    if(fstat(fd,&t)<0)return -errno;
    return S_ISREG(t.st_mode)&&t.st_size==n?0:-EIO;
}

static int move_private_bytes(int from,int to,off_t amount,int64_t deadline,
                              volatile const sig_atomic_t *cancelled)
{
    char buf[65536];
    int rc=verify_length(from,amount);
    if(rc<0)return rc;
    if(ftruncate(to,0)<0)return -errno;
    for(off_t at=0;at<amount;){
        struct timespec ts;
        if(cancelled&&*cancelled)return -ECANCELED;
        if(clock_gettime(CLOCK_MONOTONIC,&ts)<0)return -errno;
        if((int64_t)ts.tv_sec*1000+ts.tv_nsec/1000000>=deadline)return -ETIMEDOUT;
        const size_t ask=amount-at<(off_t)sizeof buf?(size_t)(amount-at):sizeof buf;
        const ssize_t k=pread(from,buf,ask,at);
        if(k<0&&errno==EINTR)continue;
        if(k<=0)return k<0?-errno:-EIO;
        for(ssize_t j=0;j<k;){
            const ssize_t n=pwrite(to,buf+j,(size_t)(k-j),at+j);
            if(n<0&&errno==EINTR)continue;
            if(n<=0)return n<0?-errno:-EIO;
            j+=n;
        }
        at+=k;
    }
    return verify_length(to,amount);
}

static void close_attempt_traces(struct pool *p)
{
    for(size_t i=0;i<RVL_PLAN_TARGETS;i++)if(p->work[i].trace>=0){
        close(p->work[i].trace);p->work[i].trace=-1;
    }
}
static int take(const char **at,const char *prefix,uint64_t limit0,uint64_t *out)
{
    const size_t plen=strlen(prefix);
    const char *p=*at;
    if(strncmp(p,prefix,plen))return -EINVAL;
    p+=plen;
    if(*p<'0'||*p>'9')return -EINVAL;
    uint64_t v=0;
    do {
        unsigned digit=(unsigned)(*p-'0');
        if(v>limit0/10||(v==limit0/10&&digit>limit0%10))return -ERANGE;
        v=v*10+digit;p++;
    }while(*p>='0'&&*p<='9');
    *at=p;*out=v;return 0;
}
static int read_pts(int fd,uint32_t bn,uint32_t bd,int64_t ts[RVL_PLAN_TARGETS],size_t count)
{
    char *buf=NULL;size_t size=0;
    int rc=file_bytes(fd,&buf,TRACE_MAX,&size);
    if(rc<0)return rc;
    size_t n=0;
    char *p=buf;
    while(*p){
        char *line=p,*end=strchr(p,'\n');
        if(!end){rc=-EINVAL;break;}
        *end='\0';p=end+1;
        if(strncmp(line,"RVL_PREVIEW row=",16))continue;
        uint64_t got,tn,td,idx;
        const char *at=line;
        if(take(&at,"RVL_PREVIEW row=",RVL_PLAN_TARGETS-1,&idx)<0||
           take(&at," pts=",INT64_MAX,&got)<0||take(&at," tb=",INT_MAX,&tn)<0||
           take(&at,"/",INT_MAX,&td)<0||*at||idx!=n||n>=count||tn!=bn||td!=bd){rc=-EINVAL;break;}
        ts[n++]=(int64_t)got;
    }
    free(buf);
    return rc<0?rc:n==count?0:-EINVAL;
}
static int save_pts(int dest,const int64_t *ts,size_t n,uint32_t bn,uint32_t bd)
{
    int fd=fcntl(dest,F_DUPFD_CLOEXEC,10);
    if(fd<0)return -errno;
    FILE *p=fdopen(fd,"w");
    if(!p){close(fd);return -EIO;}
    int bad=fprintf(p,"{\"time_base\":\"%"PRIu32"/%"PRIu32"\",\"pts\":[",bn,bd)<0;
    for(size_t i=0;i<n&&!bad;i++)if(fprintf(p,"%s%"PRId64,i?",":"",ts[i])<0)bad=1;
    if(!bad&&fputs("]}\n",p)==EOF)bad=1;
    if(fclose(p))bad=1;
    return bad?-EIO:0;
}
static int check_fds(int input,int high,int low,int dst,int dual,struct stat *source)
{
    const int fd[4]={input,high,dst,low};
    struct stat t[4];
    for(int i=0;i<(dual?4:3);i++){
        const int flags=fcntl(fd[i],F_GETFL);
        const int fdflags=fcntl(fd[i],F_GETFD);
        if(fd[i]<10 || flags<0 || fdflags<0 || !(fdflags&FD_CLOEXEC) ||
           (flags&(O_PATH|O_APPEND)) ||
           (i?(flags&O_ACCMODE)==O_RDONLY:(flags&O_ACCMODE)!=O_RDONLY) ||
           fstat(fd[i],&t[i])<0 || !S_ISREG(t[i].st_mode))
            return -EINVAL;
        for(int j=0;j<i;j++)if(t[i].st_dev==t[j].st_dev&&t[i].st_ino==t[j].st_ino)return -EINVAL;
    }
    *source=t[0];
    return 0;
}
static int input_version_matches(int fd,const struct stat *before)
{
    struct stat now;
    return fstat(fd,&now)==0 && now.st_dev==before->st_dev && now.st_ino==before->st_ino &&
        now.st_size==before->st_size && now.st_mode==before->st_mode &&
        now.st_mtim.tv_sec==before->st_mtim.tv_sec && now.st_mtim.tv_nsec==before->st_mtim.tv_nsec &&
        now.st_ctim.tv_sec==before->st_ctim.tv_sec && now.st_ctim.tv_nsec==before->st_ctim.tv_nsec;
}
int rvl_pool_write(const char *index_bin,const char *core_bin,const char *times,
                   int stage,int input,int high,int low,int dst,int left,int dual,int want_cfr24,
                   volatile const sig_atomic_t *cancelled,enum rvl_decode_route *route)
{
    enum rvl_decode_route completed=RVL_ROUTE_STANDARD;
    int rc=-EINVAL,index_fd=-1,h0=-1,l0=-1,t0=-1;
    const int original_hi=high,original_lo=low,original_pts=dst;
    char *bytes=NULL;size_t size=0,n=0;
    struct pool p={0};
    for(size_t i=0;i<RVL_PLAN_TARGETS;i++)p.work[i].trace=-1;
    struct stat file;
    const int64_t deadline=rvl_gop_deadline();
    if(deadline<0||!route||!index_bin||index_bin[0]!='/'||!core_bin||core_bin[0]!='/'||
       check_fds(input,high,low,dst,dual,&file)<0||file.st_size<=0||!S_ISREG(file.st_mode))goto done;
    index_fd=temporary(stage);
    if(index_fd<0){rc=-errno;goto done;}
    const struct scan scan={index_bin,input,index_fd,want_cfr24};
    rc=rvl_run_bounded_jobs_until(1,1,do_scan,(void *)&scan,cancelled,deadline);
    if(rc<0)goto done;
    if(!input_version_matches(input,&file)){rc=-ESTALE;goto done;}
    rc=file_bytes(index_fd,&bytes,RVL_INDEX_MAX_BYTES,&size);
    if(rc<0)goto done;
    struct rvl_verified_index idx;
    rc=rvl_read_index(bytes,size,&idx);
    if(rc<0)goto done;
    int64_t lower[RVL_PLAN_TARGETS];
    rc=rvl_gop_times(times,idx.numerator,idx.denominator,lower,&n);
    if(rc<0)goto done;
    int certified=want_cfr24&&idx.cfr24_shape&&idx.numerator==1&&idx.denominator==12288;
    if(want_cfr24==RVL_CFR24_BATCH_STRICT){
        if(!certified){rc=-ENOTSUP;goto done;}
        /* ceil(ceil(t*12288)/512)*512 is the already required exact CFR24 PTS.
         * Advance only when that exact PTS is itself an audited IDR, so it is not
         * hidden behind a fractional caller timestamp in the preceding GOP.
         * Strict batch/session has no standard semantic fallback. */
        rc=rvl_gop_advance_cfr24_idr(lower,n,idx.anchors,idx.count);
        if(rc<0)goto done;
    }
    const uint64_t slop=1+(uint64_t)idx.denominator/(24*(uint64_t)idx.numerator);
    struct rvl_plan job;
    rc=rvl_plan_make(&job,lower,n,idx.anchors,idx.count,(uint64_t)file.st_size,slop);
    if(rc<0)goto done;
#ifdef RVL_REUSE_GROUPS
    size_t per_slot[RVL_PLAN_TARGETS];
    const int coalescing=idx.static_config && job.count>4;
    if(coalescing) {
        struct rvl_plan smaller;
        rc=rvl_coalesce_plan(&job,n,4,&smaller,per_slot);
        if(rc<0)goto done;
        job=smaller;
    }
#endif
    /* Separate anonymous inodes for retryable CFR attempts. Even if a
     * killed grandchild is in the kernel, it cannot touch fallback files. */
    if(want_cfr24)completed=certified?RVL_ROUTE_CFR24:RVL_ROUTE_INELIGIBLE;
    if(certified){
        h0=temporary(stage);t0=temporary(stage);
        if(dual)l0=temporary(stage);
        if(h0<0||t0<0||(dual&&l0<0)){rc=-errno;goto done;}
        high=h0;low=l0;dst=t0;
    }
    struct rvl_gop_results final;
again:
    rc=rvl_gop_begin(&final,&job,lower,n);
    if(rc<0)goto done;
    if(ftruncate(high,(off_t)(n*3110400))<0 || (dual&&ftruncate(low,(off_t)(n*777600))<0)){
        rc=-errno;goto done;
    }
    p.jobs=job.count;
    for(size_t i=0;i<job.count;i++){
        unsigned threads=1;
        p.work[i]=(struct rvl_gop_launch){.core_path=core_bin,.values=&p.env[i],
            .input=input,.high=high,.low=low,.trace=temporary(stage),.dual=dual,.left=left,.threads=threads,
            .cfr_skip=certified};
        if(p.work[i].trace<0){rc=-errno;goto done;}
#ifdef RVL_REUSE_GROUPS
        if(coalescing)
            rc=rvl_gop_bundle_env(&p.env[i],&job.jobs[i],idx.anchors,idx.count,lower,n,per_slot,idx.numerator,idx.denominator);
        else
#endif
            rc=rvl_gop_job_env(&p.env[i],&job.jobs[i],idx.anchors,idx.count,lower,n,idx.numerator,idx.denominator);
        if(rc<0)goto done;
    }
    rc=rvl_run_bounded_jobs_until(job.count,4,worker,&p,cancelled,deadline);
    if(rc==-ENODATA&&certified&&want_cfr24==RVL_CFR24_BATCH_STRICT){rc=-ENOTSUP;goto done;}
    if(rc==-ENODATA&&certified&&!(cancelled&&*cancelled)){
        if(!input_version_matches(input,&file)){rc=-ESTALE;goto done;}
        close_attempt_traces(&p);
        /* Private attempt files cannot alias the original staging files. */
        completed=RVL_ROUTE_RETRIED;
        certified=0;high=original_hi;low=original_lo;dst=original_pts;
        goto again;
    }
    if(rc<0)goto done;
    for(size_t i=0;i<job.count;i++){
        int64_t ts[RVL_PLAN_TARGETS];
        rc=read_pts(p.work[i].trace,idx.numerator,idx.denominator,ts,job.jobs[i].count);
        if(rc<0)goto done;
        rc=rvl_gop_accept(&final,i,job.jobs[i].slots,ts,job.jobs[i].count);
        if(rc<0)goto done;
    }
    int64_t ts[RVL_PLAN_TARGETS];
    rc=rvl_gop_finish(&final,ts);
    if(rc<0)goto done;
    rc=save_pts(dst,ts,n,idx.numerator,idx.denominator);
    if(rc==0&&certified){
        rc=move_private_bytes(h0,original_hi,(off_t)(n*3110400),deadline,cancelled);
        if(rc==0&&dual)rc=move_private_bytes(l0,original_lo,(off_t)(n*777600),deadline,cancelled);
        if(rc==0)rc=save_pts(original_pts,ts,n,idx.numerator,idx.denominator);
    }
done:
    if(index_fd>=0)close(index_fd);
    if(h0>=0)close(h0);
    if(l0>=0)close(l0);
    if(t0>=0)close(t0);
    close_attempt_traces(&p);
    free(bytes);
    if(rc==0)*route=completed;
    return rc;
}
