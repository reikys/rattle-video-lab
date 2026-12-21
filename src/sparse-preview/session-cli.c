#define _GNU_SOURCE
#include "session-cli.h"
#include "session-cache.h"
#include "batch-plan.h"
#include "batch-pts.h"
#include "native-gop-command.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <linux/openat2.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/ioctl.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>

enum { LINE_CAP=1024, IDLE_MS=30000, REPORT_MS=2000 };
static volatile sig_atomic_t stopped;
static void on_signal(int s){(void)s;stopped=1;}
static int set_handlers(void){
    struct sigaction cancel={.sa_handler=on_signal},def={.sa_handler=SIG_DFL},ign={.sa_handler=SIG_IGN};
    sigset_t unblock;
    sigemptyset(&cancel.sa_mask);sigemptyset(&def.sa_mask);sigemptyset(&ign.sa_mask);
    sigemptyset(&unblock);sigaddset(&unblock,SIGINT);sigaddset(&unblock,SIGTERM);
    return sigaction(SIGINT,&cancel,NULL)||sigaction(SIGTERM,&cancel,NULL)||
           sigaction(SIGCHLD,&def,NULL)||sigaction(SIGPIPE,&ign,NULL)||
           sigprocmask(SIG_UNBLOCK,&unblock,NULL);
}
static int high(int fd){
    if(fd<0)return -1;
    const int out=fcntl(fd,F_DUPFD_CLOEXEC,10), saved=errno;
    close(fd);errno=saved;return out;
}
/* Explicit new session routes require a stable fd without symlink path components.
 * On kernels without openat2, fail closed; don't reinterpret a path. */
static int no_links(const char *path,uint64_t flags){
    const struct open_how h={.flags=flags,.resolve=RESOLVE_NO_SYMLINKS|RESOLVE_NO_MAGICLINKS};
    const long fd=syscall(SYS_openat2,AT_FDCWD,path,&h,sizeof h);
    return fd<0?-1:(int)fd;
}
static int tmp(int dir){return high(openat(dir,".",O_TMPFILE|O_RDWR|O_CLOEXEC,0600));}
static int64_t ms(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)<0)return -1;
    return (int64_t)t.tv_sec*1000+(int64_t)t.tv_nsec/1000000;
}
/* A new open-file description for pipes/terminals avoids changing external
 * O_NONBLOCK flags; local regular redirection retains its existing position. */
static int report_open(int fd){
    struct stat before,after;
    if(fstat(fd,&before)<0)return -1;
    const int flags=fcntl(fd,F_GETFL);
    if(flags<0||(flags&O_PATH)||(flags&O_ACCMODE)==O_RDONLY)return -1;
    if(S_ISREG(before.st_mode))return fcntl(fd,F_DUPFD_CLOEXEC,10);
    if(S_ISCHR(before.st_mode)){
        unsigned int ptn;
        /* Reopening a PTY master can allocate a different PTY. Do not use it. */
        if(ioctl(fd,TIOCGPTN,&ptn)==0)return -1;
        if(!isatty(fd)&&!(major(before.st_rdev)==1&&minor(before.st_rdev)==3))return -1;
    }else if(!S_ISFIFO(before.st_mode))return -1;
    char path[32];
    int n=snprintf(path,sizeof path,"/proc/self/fd/%d",fd);
    if(n<0||(size_t)n>=sizeof path)return -1;
    const int out=high(open(path,O_WRONLY|O_NONBLOCK|O_NOCTTY|O_CLOEXEC));
    if(out<0)return -1;
    if(fstat(out,&after)<0||after.st_dev!=before.st_dev||after.st_ino!=before.st_ino||
       after.st_rdev!=before.st_rdev){close(out);return -1;}
    return out;
}
static int report_write(int fd,const char *line,size_t n,int cancel){
    if(fd<0)return -EBADF;
    const int64_t start=ms();
    if(start<0||start>INT64_MAX-REPORT_MS)return -EIO;
    const int64_t stop=start+REPORT_MS;
    while(n){
        if(cancel&&stopped)return -ECANCELED;
        const int64_t now=ms();
        if(now<0)return -EIO;
        if(now>=stop)return -ETIMEDOUT;
        struct pollfd p={.fd=fd,.events=POLLOUT};
        int ready=poll(&p,1,(int)(stop-now));
        if(ready<0){if(errno==EINTR)continue;return -errno;}
        if(!ready)return -ETIMEDOUT;
        if(p.revents&(POLLERR|POLLHUP|POLLNVAL))return -EPIPE;
        const ssize_t k=write(fd,line,n);
        if(k<0){if(errno==EAGAIN||errno==EINTR)continue;return -errno;}
        if(!k)return -EIO;
        line+=k;n-=(size_t)k;
    }
    return 0;
}
static int fail(const char *code,int committed){
    char line[160];
    const int n=snprintf(line,sizeof line,committed?
        "{\"ok\":false,\"error\":\"%s\",\"output_committed\":true}\n":
        "{\"ok\":false,\"error\":\"%s\"}\n",code);
    const int err=report_open(STDERR_FILENO);
    if(err>=0){
        if(n>0&&(size_t)n<sizeof line)(void)report_write(err,line,(size_t)n,0);
        close(err);
    }
    return committed?3:2;
}
struct line_reader { unsigned char batch[2048]; size_t from,to; };
/* Return 1 for exactly one newline-terminated bounded request, 0 for clean EOF. */
static int line_read(struct line_reader *r,unsigned char out[LINE_CAP],size_t *len){
    size_t used=0;
    const int64_t start=ms();
    if(start<0||start>INT64_MAX-IDLE_MS)return -EIO;
    const int64_t deadline=start+IDLE_MS;
    for(;;){
        if(stopped)return -ECANCELED;
        while(r->from<r->to){
            if(used==LINE_CAP)return -E2BIG;
            unsigned char v=r->batch[r->from++];
            if(!v)return -EINVAL;
            out[used++]=v;
            if(v=='\n'){*len=used;return 1;}
        }
        const int64_t now=ms();
        if(now<0)return -EIO;
        if(now>=deadline)return -ETIMEDOUT;
        struct pollfd p={.fd=STDIN_FILENO,.events=POLLIN};
        int ok=poll(&p,1,(int)(deadline-now));
        if(ok<0){if(errno==EINTR)continue;return -errno;}
        if(!ok)return -ETIMEDOUT;
        ssize_t n=read(STDIN_FILENO,r->batch,sizeof r->batch);
        if(n<0){if(errno==EINTR||errno==EAGAIN)continue;return -errno;}
        if(!n)return used?-EBADMSG:0;
        r->from=0;r->to=(size_t)n;
    }
}
static int wr(int fd,const void *in,size_t n){
    const unsigned char *p=in;
    while(n){
        const ssize_t k=write(fd,p,n);
        if(k<0){if(errno==EINTR&&!stopped)continue;return -errno;}
        if(!k)return -EIO;
        p+=k;n-=(size_t)k;
    }
    return 0;
}
static int stat_matches(const struct stat *now,const struct stat *s){
    return S_ISREG(now->st_mode)&&now->st_dev==s->st_dev&&now->st_ino==s->st_ino&&
        now->st_size==s->st_size&&now->st_mtim.tv_sec==s->st_mtim.tv_sec&&now->st_mtim.tv_nsec==s->st_mtim.tv_nsec&&
        now->st_ctim.tv_sec==s->st_ctim.tv_sec&&now->st_ctim.tv_nsec==s->st_ctim.tv_nsec;
}
static int same_version(int fd,const struct stat *s){
    struct stat now;
    return fstat(fd,&now)==0&&stat_matches(&now,s);
}
static int siblings(char bin[PATH_MAX],char index[PATH_MAX]){
    char path[PATH_MAX];
    ssize_t n=readlink("/proc/self/exe",path,sizeof path-1);
    if(n<=0||n>=(ssize_t)sizeof path-1)return -EINVAL;
    path[n]='\0';
    char *slash=strrchr(path,'/');
    if(!slash)return -EINVAL;
    slash[1]='\0';
    const int a=snprintf(bin,PATH_MAX,"%srvl-preview-core",path),
        b=snprintf(index,PATH_MAX,"%srvl-preview-index",path);
    return a>0&&a<PATH_MAX&&b>0&&b<PATH_MAX?0:-EINVAL;
}
static int stage_new(int dir,char name[48]){
    for(unsigned attempt=0;attempt<8;attempt++){
        unsigned long long rnd=0;
        ssize_t n;
        do n=getrandom(&rnd,sizeof rnd,0);while(n<0&&errno==EINTR&&!stopped);
        if(n!=(ssize_t)sizeof rnd)return -EIO;
        int k=snprintf(name,48,".rvl-session-%016llx",rnd);
        if(k<0||k>=48)return -EOVERFLOW;
        if(mkdirat(dir,name,0700)==0)return 0;
        if(errno!=EEXIST)return -errno;
    }
    return -EEXIST;
}
static int read_pts(int fd,unsigned char out[4096],size_t *n){
    struct stat s;
    if(fstat(fd,&s)<0)return -errno;
    if(!S_ISREG(s.st_mode)||s.st_size<1||s.st_size>4096)return -EINVAL;
    size_t pos=0;
    while(pos<(size_t)s.st_size){
        if(stopped)return -ECANCELED;
        const ssize_t got=pread(fd,out+pos,(size_t)s.st_size-pos,(off_t)pos);
        if(got<0){if(errno==EINTR)continue;return -errno;}
        if(!got)return -EIO;
        pos+=(size_t)got;
    }
    *n=pos;return 0;
}
static int store_pts(int fd,const uint64_t *pts,size_t n){
    char s[1024];
    const char head[]="{\"time_base\":\"1/12288\",\"pts\":[";
    memcpy(s,head,sizeof head-1);
    size_t at=sizeof head-1;
    for(size_t i=0;i<n;i++){
        const int k=snprintf(s+at,sizeof s-at,"%s%"PRIu64,i?",":"",pts[i]);
        if(k<0||(size_t)k>=sizeof s-at)return -ERANGE;
        at+=(size_t)k;
    }
    if(sizeof s-at<3)return -ERANGE;
    memcpy(s+at,"]}\n",3);
    return wr(fd,s,at+3);
}
struct session {
    int dir,source,left,report;
    struct stat version,core_version,index_version;
    struct rvl_session_cache cache;
    const char *core,*index;
};
/* Detect normal package replacement; it is not hostile-path exec attestation.
 * The trusted installation, including its libraries, must remain immutable. */
static int runtime_matches(const struct session *s){
    struct stat core,index;
    return stat(s->core,&core)==0&&stat(s->index,&index)==0&&
        stat_matches(&core,&s->core_version)&&stat_matches(&index,&s->index_version);
}
static int request(struct session *s,const struct rvl_batch_plan *p,const uint64_t *pts){
    const char *leaf=p->job[0].name;
    struct stat collision;
    if(fstatat(s->dir,leaf,&collision,AT_SYMLINK_NOFOLLOW)==0)return fail("output_exists",0);
    if(errno!=ENOENT)return fail("output_access",0);
    if(!same_version(s->source,&s->version))return fail("input_changed",0);
    if(!runtime_matches(s))return fail("runtime_changed",0);
    struct rvl_batch_plan missing={0};
    for(size_t i=0;i<p->unique_count;i++){
        size_t slot;
        const int rc=rvl_session_cache_lookup(&s->cache,pts[i],&slot);
        if(rc==-ENOENT)missing.unique[missing.unique_count++]=p->unique[i];
        else if(rc)return fail("manifest",0);
    }
    if(missing.unique_count>s->cache.limit-s->cache.count)return fail("cache_capacity",0);
    if(stopped)return fail("cancelled",0);
    char name[48]="";
    if(stage_new(s->dir,name)<0)return fail(stopped?"cancelled":"output_stage",0);
    int stage=high(openat(s->dir,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC));
    int raw=-1,timestamps=-1,final=-1,final_pts=-1,published=0;
    const char *why=NULL;
    if(stage<0){why="output_stage";goto done;}
    if(missing.unique_count){
        char times[RVL_BATCH_TIMES_TEXT];
        unsigned char bytes[4096];size_t size=0;
        uint64_t miss_pts[RVL_BATCH_MAX_TIMES];
        if(rvl_batch_times(&missing,times,sizeof times)<0){why="manifest";goto done;}
        raw=tmp(stage);timestamps=tmp(stage);
        if(raw<0||timestamps<0){why="staging_files";goto done;}
        enum rvl_decode_route route=RVL_ROUTE_STANDARD;
        const int rc=rvl_pool_write(s->index,s->core,times,stage,s->source,raw,-1,timestamps,s->left,0,RVL_CFR24_BATCH_STRICT,&stopped,&route);
        if(rc<0||route!=RVL_ROUTE_CFR24){why=rc==-ENOTSUP?"input_unsupported":rc==-ETIMEDOUT?"worker_timeout":"decode";goto done;}
        if(!same_version(s->source,&s->version)){why="input_changed";goto done;}
        if(!runtime_matches(s)){why="runtime_changed";goto done;}
        if(read_pts(timestamps,bytes,&size)<0||rvl_batch_pts(bytes,size,&missing,miss_pts)<0){why="output_pts";goto done;}
        if(rvl_session_cache_commit(&s->cache,raw,miss_pts,missing.unique_count,&stopped)<0){why="cache_store";goto done;}
    }
    final=openat(stage,"out.1080",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    final_pts=openat(stage,"pts.json",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(final<0||final_pts<0){why="output_access";goto done;}
    if(rvl_session_cache_emit(&s->cache,final,pts,p->unique_count,&stopped)<0||
       store_pts(final_pts,pts,p->unique_count)<0){why="output_write";goto done;}
    if(fsync(final)<0||fsync(final_pts)<0||fsync(stage)<0){why="output_sync";goto done;}
    if(!same_version(s->source,&s->version)){why="input_changed";goto done;}
    if(!runtime_matches(s)){why="runtime_changed";goto done;}
    if(stopped){why="cancelled";goto done;}
    if(syscall(SYS_renameat2,s->dir,name,s->dir,leaf,RENAME_NOREPLACE)<0){
        why=errno==EEXIST?"output_exists":"output_publish";goto done;
    }
    published=1;
    if(fsync(s->dir)<0)why="output_sync";
done:
    if(!published&&stage>=0){unlinkat(stage,"out.1080",0);unlinkat(stage,"pts.json",0);}
    const int fds[]={final_pts,final,timestamps,raw,stage};
    for(size_t i=0;i<sizeof fds/sizeof fds[0];i++)if(fds[i]>=0)close(fds[i]);
    if(!published)unlinkat(s->dir,name,AT_REMOVEDIR);
    if(why)return fail(stopped&&!published?"cancelled":why,published);
    if(!published)return fail("output_publish",0);
    char message[192];
    const int m=snprintf(message,sizeof message,
        "{\"ok\":true,\"job\":\"%s\",\"frames\":%u,\"hits\":%u,\"misses\":%u,\"decode_route\":\"cfr24\"}\n",
        leaf,p->unique_count,p->unique_count-missing.unique_count,missing.unique_count);
    if(m<0||(size_t)m>=sizeof message||report_write(s->report,message,(size_t)m,1)<0)return fail("report_delivery",1);
    return 0;
}
int rvl_session_main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"--help")){
        puts("rvl-preview session --input FILE --output-root PRIVATE_DIRECTORY [--chroma center|left]");
        puts("One job ID, one TAB, then increasing rational timestamps per stdin line; caller can read each JSON result before sending the next request.");
        puts("At most 8 requests and 32 distinct frames from one unchanged CFR24 source; no overwrite or fallback.");
        puts("Ready opens the session, not media certification. End input at EOF or after the eighth response.");
        puts("30-second input deadline per request. Reports support ordinary pipes, regular files, or terminal slaves.");
        puts("Use a trusted, unchanged local installation and private destination.");
        return 0;
    }
    if(argc!=5&&argc!=7)return fail("arguments",0);
    const char *input=NULL,*out=NULL,*chroma=NULL;
    for(int i=1;i<argc;i+=2){
        const char **slot=NULL;
        if(!strcmp(argv[i],"--input"))slot=&input;
        else if(!strcmp(argv[i],"--output-root"))slot=&out;
        else if(!strcmp(argv[i],"--chroma"))slot=&chroma;
        if(!slot||*slot||!argv[i+1][0])return fail("arguments",0);
        *slot=argv[i+1];
    }
    if(!input||!out||(chroma&&strcmp(chroma,"center")&&strcmp(chroma,"left")))return fail("arguments",0);
    stopped=0;
    if(set_handlers())return fail("signal_setup",0);
    int rc=0,c=-1,report=-1;
    char bin[PATH_MAX],idx[PATH_MAX];
    if(siblings(bin,idx)<0)return fail("runtime_path",0);
    struct session s={.dir=-1,.source=-1,.left=chroma&&!strcmp(chroma,"left"),.core=bin,.index=idx,.report=-1};
    if(stat(bin,&s.core_version)<0||stat(idx,&s.index_version)<0||
       !S_ISREG(s.core_version.st_mode)||!S_ISREG(s.index_version.st_mode)||
       s.core_version.st_size<=0||s.index_version.st_size<=0)return fail("runtime_path",0);
    report=report_open(STDOUT_FILENO);
    if(report<0)return fail("report_delivery",0);
    s.report=report;
    struct stat dir;
    s.dir=high(no_links(out,O_RDONLY|O_DIRECTORY|O_CLOEXEC));
    if(s.dir<0||fstat(s.dir,&dir)<0||!S_ISDIR(dir.st_mode)||dir.st_uid!=geteuid()||(dir.st_mode&0077)){
        rc=fail("output_root",0);goto done;
    }
    s.source=high(no_links(input,O_RDONLY|O_CLOEXEC|O_NONBLOCK));
    if(s.source<0||fstat(s.source,&s.version)<0||!S_ISREG(s.version.st_mode)||s.version.st_size<=0||
       s.version.st_size>INT64_C(1073741824)){rc=fail("input_file",0);goto done;}
    if(flock(s.source,LOCK_SH|LOCK_NB)<0){rc=fail("input_busy",0);goto done;}
    if(!same_version(s.source,&s.version)){rc=fail("input_changed",0);goto done;}
    c=tmp(s.dir);
    if(c<0||rvl_session_cache_init(&s.cache,c,RVL_SESSION_MAX_FRAMES)<0){rc=fail("cache_open",0);goto done;}
    const char ready[]="{\"ok\":true,\"status\":\"ready\",\"max_jobs\":8,\"max_cached_frames\":32}\n";
    int opening=report_write(report,ready,sizeof ready-1,1);
    if(opening<0){rc=fail(opening==-ECANCELED||stopped?"cancelled":"report_delivery",0);goto done;}
    struct line_reader reader={0};
    for(size_t i=0;i<RVL_BATCH_MAX_JOBS;i++){
        unsigned char wire[LINE_CAP];size_t n=0;
        uint64_t pts[RVL_BATCH_MAX_TIMES];struct rvl_batch_plan p={0};
        int result=line_read(&reader,wire,&n);
        if(!result)break;
        if(result<0){
            const char *err=result==-ECANCELED?"cancelled":result==-EINVAL?"manifest":
                result==-EBADMSG?"incomplete_request":result==-E2BIG?"request_too_long":
                result==-ETIMEDOUT?"request_timeout":"request_read";
            rc=fail(err,0);break;
        }
        if(rvl_batch_parse(wire,n,&p)<0||p.count!=1||rvl_batch_cfr24_targets(&p,pts)<0){
            rc=fail("manifest",0);break;
        }
        rc=request(&s,&p,pts);
        if(rc)break;
    }
done:
    if(report>=0)close(report);
    if(c>=0)close(c);
    if(s.source>=0)close(s.source);
    if(s.dir>=0)close(s.dir);
    return rc;
}
