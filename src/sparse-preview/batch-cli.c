#define _GNU_SOURCE
#include "batch-cli.h"
#include "batch-plan.h"
#include "batch-pts.h"
#include "batch-output.h"
#include "native-gop-command.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static volatile sig_atomic_t cancelled;
static void cancel(int sig){(void)sig;cancelled=1;}
static int failure(const char *code,int committed){
    if(committed)fprintf(stderr,"{\"ok\":false,\"error\":\"%s\",\"output_committed\":true}\n",code);
    else fprintf(stderr,"{\"ok\":false,\"error\":\"%s\"}\n",code);
    return committed?3:2;
}
static int high(int fd){
    if(fd<0)return -1;
    const int copy=fcntl(fd,F_DUPFD_CLOEXEC,10);
    const int old=errno;close(fd);errno=old;return copy;
}
static int read_bounded(int fd,unsigned char *buf,size_t cap,size_t *length){
    struct stat st;if(fstat(fd,&st)<0)return -errno;
    if(!S_ISREG(st.st_mode)||st.st_size<=0||(uint64_t)st.st_size>cap)return -EINVAL;
    size_t done=0,n=(size_t)st.st_size;
    while(done<n){
        if(cancelled)return -ECANCELED;
        const ssize_t got=pread(fd,buf+done,n-done,(off_t)done);
        if(got<0){if(errno==EINTR)continue;return -errno;}
        if(!got)return -EIO;
        done+=(size_t)got;
    }
    unsigned char byte;
    ssize_t tail;
    do tail=pread(fd,&byte,1,(off_t)done);while(tail<0&&errno==EINTR&&!cancelled);
    if(tail!=0)return -EINVAL;
    *length=done;return 0;
}
static int unchanged(const struct stat *a,const struct stat *b){
    return S_ISREG(b->st_mode)&&a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
           a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
           a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int stage_create(int dir,char name[64]){
    for(unsigned j=0;j<8;j++){
        unsigned long long random=0;
        ssize_t got;
        do got=getrandom(&random,sizeof random,0);while(got<0&&errno==EINTR&&!cancelled);
        if(got!=(ssize_t)sizeof random)return -1;
        const int n=snprintf(name,64,".rvl-batch-%016llx",random);
        if(n<0||n>=64)return -1;
        if(mkdirat(dir,name,0700)==0)return 0;
        if(errno!=EEXIST)return -1;
    }
    return -1;
}
static void clear_stage(int dir,int stage,const char *name,const struct rvl_batch_plan *p){
    if(stage>=0){
        for(unsigned i=0;i<p->count;i++){
            const char *job=p->job[i].name;
            const int j=openat(stage,job,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
            if(j<0)continue;
            unlinkat(j,"out.1080",0);unlinkat(j,"pts.json",0);
            close(j);unlinkat(stage,job,AT_REMOVEDIR);
        }
        unlinkat(stage,".batch-raw",0);unlinkat(stage,".batch-pts",0);
    }
    if(dir>=0&&*name)unlinkat(dir,name,AT_REMOVEDIR);
}
static int sibling_paths(char bin[PATH_MAX],char index[PATH_MAX]){
    char base[PATH_MAX];
    const ssize_t n=readlink("/proc/self/exe",base,sizeof base-1);
    if(n<=0||n>=(ssize_t)sizeof base-1)return -EINVAL;
    base[n]='\0';
    char *sep=strrchr(base,'/');if(!sep)return -EINVAL;sep[1]='\0';
    const int a=snprintf(bin,PATH_MAX,"%srvl-preview-core",base);
    const int b=snprintf(index,PATH_MAX,"%srvl-preview-index",base);
    return a>0&&b>0&&a<PATH_MAX&&b<PATH_MAX?0:-EINVAL;
}
int rvl_batch_main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"--help")){
        puts("rvl-preview batch --input FILE --manifest REQUESTS.tsv --output-dir NEW_DIRECTORY [--chroma center|left]");
        puts("Each manifest row: JOB_ID, one TAB, then increasing rational timestamps separated by commas.");
        puts("CFR24-certified progressive 4K H.264 MP4, 1080p output only, max 8 jobs and 32 distinct requests.");
        puts("Times that select the same frame must be identical across jobs. No overwrite or unsupported fallback.");
        puts("Use trusted immutable local inputs and a privately owned, trusted output parent.");
        return 0;
    }
    const char *input=NULL,*manifest=NULL,*dest=NULL,*chroma=NULL;
    if(argc!=7&&argc!=9)return failure("arguments",0);
    for(int i=1;i<argc;i+=2){
        const char **slot=NULL;
        if(!strcmp(argv[i],"--input"))slot=&input;
        else if(!strcmp(argv[i],"--manifest"))slot=&manifest;
        else if(!strcmp(argv[i],"--output-dir"))slot=&dest;
        else if(!strcmp(argv[i],"--chroma"))slot=&chroma;
        if(!slot||*slot||!argv[i+1][0])return failure("arguments",0);
        *slot=argv[i+1];
    }
    if(!input||!manifest||!dest||strlen(dest)>=PATH_MAX||(chroma&&strcmp(chroma,"left")&&strcmp(chroma,"center")))
        return failure("arguments",0);
    const int left=chroma&&!strcmp(chroma,"left");
    struct rvl_batch_plan plan={0};
    unsigned char buf[RVL_BATCH_MAX_MANIFEST]; size_t length=0;
    uint64_t pts[RVL_BATCH_MAX_TIMES];
    struct stat before,after,manifest_before,manifest_after;
    int mf=-1,dir=-1,stage=-1,source=-1,raw=-1,j=-1,staging=0,committed=0;
    const char *why=NULL;
    char name[64]="",bin[PATH_MAX],index[PATH_MAX],times[RVL_BATCH_TIMES_TEXT],path[PATH_MAX];
    cancelled=0;
    struct sigaction sa={0},clean={0};sigset_t mask;
    sa.sa_handler=cancel;clean.sa_handler=SIG_DFL;
    sigemptyset(&sa.sa_mask);sigemptyset(&clean.sa_mask);sigemptyset(&mask);
    sigaddset(&mask,SIGINT);sigaddset(&mask,SIGTERM);
    if(sigaction(SIGINT,&sa,NULL)<0||sigaction(SIGTERM,&sa,NULL)<0||sigaction(SIGCHLD,&clean,NULL)<0||sigprocmask(SIG_UNBLOCK,&mask,NULL)<0)
        return failure("signal_setup",0);
    mf=high(open(manifest,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
    if(mf<0||flock(mf,LOCK_SH|LOCK_NB)<0||fstat(mf,&manifest_before)<0||
       read_bounded(mf,buf,sizeof buf,&length)<0||fstat(mf,&manifest_after)<0||
       !unchanged(&manifest_before,&manifest_after)||rvl_batch_parse(buf,length,&plan)<0||
       rvl_batch_times(&plan,times,sizeof times)<0){why="batch_manifest";goto done;}
    if(rvl_batch_cfr24_targets(&plan,pts)<0){why="batch_cfr_alias";goto done;}
    if(sibling_paths(bin,index)<0){why="runtime_path";goto done;}
    strcpy(path,dest);char *sep=strrchr(path,'/');const char *leaf=sep?sep+1:path;
    if(!*leaf||!strcmp(leaf,".")||!strcmp(leaf,"..")||strlen(leaf)>NAME_MAX){why="bad_output_name";goto done;}
    if(sep)*sep='\0';
    dir=high(open(sep?(*path?path:"/"):".",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));
    if(dir<0){why="output_parent";goto done;}
    if(fstatat(dir,leaf,&before,AT_SYMLINK_NOFOLLOW)==0){why="output_exists";goto done;}
    if(errno!=ENOENT){why="output_access";goto done;}
    source=high(open(input,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
    if(source<0||fstat(source,&before)<0||!S_ISREG(before.st_mode)||before.st_size<=0||
       before.st_size>INT64_C(1073741824)){why="input_file";goto done;}
    if(flock(source,LOCK_SH|LOCK_NB)<0){why="input_busy";goto done;}
    if(fstat(source,&after)<0||!unchanged(&before,&after)){why="input_changed";goto done;}
    if(cancelled){why="cancelled";goto done;}
    if(stage_create(dir,name)<0){why="staging";goto done;}
    staging=1;
    stage=high(openat(dir,name,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));
    if(stage<0){why="staging";goto done;}
    raw=high(openat(stage,".batch-raw",O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));
    j=high(openat(stage,".batch-pts",O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));
    if(raw<0||j<0){why="output_access";goto done;}
    enum rvl_decode_route route=RVL_ROUTE_STANDARD;
    const int ran=rvl_pool_write(index,bin,times,stage,source,raw,-1,j,left,0,RVL_CFR24_BATCH_STRICT,&cancelled,&route);
    if(ran<0){why=ran==-ENOTSUP?"batch_cfr_required":ran==-ETIMEDOUT?"worker_timeout":"pool_validation";goto done;}
    if(route!=RVL_ROUTE_CFR24){why="batch_cfr_required";goto done;}
    if(read_bounded(j,buf,4096,&length)<0||rvl_batch_pts(buf,length,&plan,pts)<0){why="output_validation";goto done;}
    const int scatter=rvl_batch_scatter(stage,raw,&plan,pts,3110400,&cancelled);
    if(scatter<0){why="output_scatter";goto done;}
    if(unlinkat(stage,".batch-raw",0)<0||unlinkat(stage,".batch-pts",0)<0||fsync(stage)<0){why="output_sync";goto done;}
    if(fstat(source,&after)<0||!unchanged(&before,&after)){why="input_changed";goto done;}
    if(cancelled){why="cancelled";goto done;}
    if(syscall(SYS_renameat2,dir,name,dir,leaf,RENAME_NOREPLACE)<0){why=errno==EEXIST?"output_exists":"output_publish";goto done;}
    staging=0;committed=1;
    if(fsync(dir)<0)why="output_sync";
done:
    if(staging)clear_stage(dir,stage,name,&plan);
    const int fds[]={j,raw,source,stage,dir,mf};
    for(size_t n=0;n<sizeof fds/sizeof fds[0];n++)if(fds[n]>=0)close(fds[n]);
    if(why)return failure(cancelled&&!committed?"cancelled":why,committed);
    if(!committed)return failure("output_publish",0);
    signal(SIGPIPE,SIG_IGN);
    if(printf("{\"ok\":true,\"jobs\":%u,\"unique_frames\":%u,\"decode_route\":\"cfr24\"}\n",
              plan.count,plan.unique_count)<0||fflush(stdout)==EOF)return failure("report_delivery",1);
    return 0;
}
