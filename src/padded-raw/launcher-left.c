/* Raw multi-resolution CLI; the Rattle engine owns all image processing. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <linux/fs.h>
#include <linux/falloc.h>
#include <linux/openat2.h>
#include <sys/syscall.h>
#include <limits.h>
#include <signal.h>
#include <sched.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef RVL_PYRAMID_VERSION
#define RVL_PYRAMID_VERSION "development"
#endif
static bool half_only;
static bool adjacent_engine(char path[PATH_MAX],bool gamma,bool padded,bool left){
    ssize_t n=readlink("/proc/self/exe",path,PATH_MAX-1);
    if(n<0 || n>=PATH_MAX-1)return false;
    path[n]=0;
    char *slash=strrchr(path,'/');
    const char *component=half_only?"rvl-pyramid-nv12-padded-left-half-core":left?"rvl-pyramid-nv12-padded-left-core":padded?(gamma?"rvl-pyramid-nv12-padded-gamma-core":"rvl-pyramid-nv12-padded-core"):gamma?"rvl-pyramid-nv12-gamma08-core":"rvl-pyramid-nv12-core";
    const size_t bytes=strlen(component)+1;
    if(!slash||(size_t)(slash-path)+bytes>=PATH_MAX)return false;
    memcpy(slash+1,component,bytes);
    return access(path,X_OK)==0;
}

static const uint64_t input_len=UINT64_C(12441600), full_len=UINT64_C(3110400), small_len=UINT64_C(777600);
static const char full_name[]="half-1920x1080.nv12";
static const char small_name[]="quarter-960x540.nv12";
enum {usage=2,geometry=3,exists=4,io=5,engine_fail=6,report=7,platform=8,cancelled=130};
static const char *error_name(int code) {
    switch(code) {
    case usage:return "invalid_usage"; case geometry:return "invalid_input";
    case exists:return "output_exists"; case io:return "io_error";
    case engine_fail:return "engine_failed"; case platform:return "unsupported_cpu"; case cancelled:return "cancelled";
    default:return "unknown";
    }
}
static double started_ms;
static bool committed;
static bool gamma_enabled,padded_enabled,left_enabled;
static unsigned workers_used;
static int trusted_open(const char *path,unsigned int flags){
    struct open_how how={.flags=flags,.resolve=RESOLVE_NO_SYMLINKS|RESOLVE_NO_MAGICLINKS};
    return (int)syscall(SYS_openat2,AT_FDCWD,path,&how,sizeof how);
}
static bool synced(int fd){
    int rc;
    do rc=fsync(fd);while(rc<0&&errno==EINTR);
    return rc==0;
}
static double monotonic_ms(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)<0) return -1.0;
    return 1000.0*(double)t.tv_sec+(double)t.tv_nsec/1000000.0;
}
static const char *remediation(int code){
    switch(code){
    case usage:return "Specify --chroma-center, or --chroma-left with --padded-i420 and no gamma, plus a new output directory.";
    case geometry:return padded_enabled?"Verify 1 to 240 complete 3840x2160 I420 frames with 4096/2048/2048-byte row strides.":"Verify complete packed 3840x2160 8-bit I420 frames.";
    case exists:return "Choose a new output directory; existing paths are not overwritten.";
    case io:return committed?"Output was renamed; verify durability and do not overwrite it when retrying.":"Verify input access, free space, and writable destination.";
    case engine_fail:return "Use the intact verified bundle and retry in a trusted directory.";
    case platform:return "Use a Linux x86-64-v3 host with AVX2.";
    case cancelled:return "The run was cancelled. Verify the destination before retrying.";
    default:return "Check stderr before retrying.";
    }
}
static int result(bool json,int code,uint64_t frames) {
    if(json) {
        const double ended=monotonic_ms();
        printf("{\"schema_version\":1,\"status\":\"%s\",\"elapsed_ms\":",code?"error":"ok");
        if(started_ms>=0 && ended>=started_ms) printf("%.3f",ended-started_ms);
        else fputs("null",stdout);
        printf(",\"output_committed\":%s",committed?"true":"false");
        if(left_enabled && !code) fputs(",\"chroma_location\":\"left\"",stdout);
        if(gamma_enabled && !code) fputs(",\"luma_curve\":\"gamma08\"",stdout);
        if(padded_enabled && !code) printf(",\"input_layout\":\"i420_stride_4096_2048_2048\",\"workers\":%u",workers_used);
        if(code) printf(",\"frames\":null,\"half\":null,\"quarter\":null,\"error\":{\"code\":\"%s\",\"remediation\":\"%s\"}}\n",error_name(code),remediation(code));
        else if(half_only) printf(",\"frames\":%" PRIu64 ",\"half\":\"%s\",\"quarter\":null,\"error\":null}\n",frames,full_name);
        else printf(",\"frames\":%" PRIu64 ",\"half\":\"%s\",\"quarter\":\"%s\",\"error\":null}\n",frames,full_name,small_name);
        if(fflush(stdout)==EOF || ferror(stdout)){
            fprintf(stderr,"report_delivery_failed: verify the destination before retrying.\n");
            return report;
        }
    } else if(code) fprintf(stderr,"%s: %s\n",error_name(code),remediation(code));
    else if(half_only) printf("%" PRIu64 " frame(s): %s\n",frames,full_name);
    else printf("%" PRIu64 " frame(s): %s, %s\n",frames,full_name,small_name);
    return code;
}
static bool write_all(int fd,const uint8_t *p,size_t size){
    while(size){
        ssize_t n=write(fd,p,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0) return false;
        p+=n;size-=(size_t)n;
    }
    return true;
}
static bool same_input(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino && a->st_mode==b->st_mode && a->st_size==b->st_size && a->st_mtim.tv_sec==b->st_mtim.tv_sec &&
        a->st_mtim.tv_nsec==b->st_mtim.tv_nsec && a->st_ctim.tv_sec==b->st_ctim.tv_sec &&
        a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
#ifdef RVL_TEST_PREALLOC
static bool reserve_without_changing_length(int fd,off_t expected){
    if(!expected)return true;
    int rc;
    do{rc=fallocate(fd,FALLOC_FL_KEEP_SIZE,0,expected);}while(rc<0 && errno==EINTR);
    return rc==0 || errno==EOPNOTSUPP || errno==ENOSYS || errno==EINVAL;
}
#endif

static bool length_is(int fd,uint64_t len){
    struct stat s;
    return fstat(fd,&s)==0 && S_ISREG(s.st_mode) && s.st_size>=0 && (uint64_t)s.st_size==len;
}
static bool stopping(int sig){return sig==SIGINT || sig==SIGTERM || sig==SIGHUP;}
static bool pending_stop(const sigset_t *signals){
    const struct timespec no_wait={0,0};
    int sig;
    do {sig=sigtimedwait(signals,NULL,&no_wait);} while(sig==SIGCHLD || (sig<0 && errno==EINTR));
    return stopping(sig);
}
static int await_engine(pid_t pid,const sigset_t *signals){
    int status=0;
    for(;;){
        if(pending_stop(signals)){
            kill(pid,SIGKILL);
            while(waitpid(pid,&status,0)<0 && errno==EINTR){}
            return cancelled;
        }
        pid_t got=waitpid(pid,&status,WNOHANG);
        if(got==pid) return WIFEXITED(status) && WEXITSTATUS(status)==0 ? 0 : engine_fail;
        if(got<0 && errno!=EINTR) return engine_fail;
        int sig=sigwaitinfo(signals,NULL);
        if(stopping(sig) || (sig<0 && errno!=EINTR)){
            kill(pid,SIGKILL);
            while(waitpid(pid,&status,0)<0 && errno==EINTR){}
            return stopping(sig) ? cancelled : io;
        }
    }
}
static void cancel_group(pid_t pids[4]){
    for(unsigned j=0;j<4;j++)if(pids[j]>0) (void)kill(pids[j],SIGKILL);
    for(unsigned j=0;j<4;j++)if(pids[j]>0){
        int status;
        while(waitpid(pids[j],&status,0)<0 && errno==EINTR){}
        pids[j]=0;
    }
}
static int await_group(pid_t pids[4],const sigset_t *signals){
    for(;;){
        if(pending_stop(signals)){cancel_group(pids);return cancelled;}
        unsigned left=0;
        for(unsigned j=0;j<4;j++)if(pids[j]>0){
            int status;
            pid_t got;
            do got=waitpid(pids[j],&status,WNOHANG);while(got<0&&errno==EINTR);
            if(!got){left++;continue;}
            if(got<0){
                if(errno==ECHILD)pids[j]=0;
                cancel_group(pids);return engine_fail;
            }
            pids[j]=0;
            if(!WIFEXITED(status)||WEXITSTATUS(status)!=0){
                cancel_group(pids);return engine_fail;
            }
        }
        if(!left)return 0;
        int sig=sigwaitinfo(signals,NULL);
        if(stopping(sig)||(sig<0&&errno!=EINTR)){
            cancel_group(pids);return stopping(sig)?cancelled:io;
        }
    }
}
static bool cpu_ready(void){
#if defined(RVL_TEST_NO_V3)
    return false;
#elif defined(RVL_REQUIRE_V3)
# if defined(__x86_64__) && defined(__GNUC__)
    __builtin_cpu_init();
    return __builtin_cpu_supports("x86-64-v3")!=0;
# else
    return false;
# endif
#else
    return true;
#endif
}

int main(int argc,char **argv){
    started_ms=monotonic_ms();
    signal(SIGPIPE,SIG_IGN);
    if(argc==2 && !strcmp(argv[1],"--version")){
        puts("Rattle Video Lab NV12 Pyramid " RVL_PYRAMID_VERSION);return 0;
    }
    if(argc==2 && !strcmp(argv[1],"--help")){
        puts("Usage: rattle-pyramid-nv12 --input FILE --output-dir NEW_PATH (--chroma-center | --chroma-left) [--luma-gamma-08] [--padded-i420] [--half-only] [--json]\n"
             "--luma-gamma-08 applies a fixed gamma 0.8 luma code-value curve after each resize. No chroma or transfer conversion.\n"
             "--chroma-left requires --padded-i420 and cannot be combined with gamma. Raw input chroma must match the declared format.\n"
             "--half-only: emit only 1920x1080 NV12; requires padded LEFT input.\n"
             "--padded-i420: 1 to 240 frames, 4096/2048/2048-byte Y/U/V row strides, at most four workers.\n"
             "Requires Linux openat2, trusted paths without symlinks, 8-bit 3840x2160 I420, and a new directory. No overwrite.\n"
             "Default output: half-1920x1080.nv12 and quarter-960x540.nv12. With --half-only: only half-1920x1080.nv12. No overwrite.\n"
             "Keep the worker binaries beside the launcher. Exit 7 means JSON report delivery failed.");
        return 0;
    }
    const char *source=NULL,*target=NULL,*exe=NULL;
    bool json=false,center=false,left=false,bad=false,gamma=false,padded=false;
    for(int i=1;i<argc;i++){
        if(!strcmp(argv[i],"--json")){if(json) bad=true;json=true;}
        else if(!strcmp(argv[i],"--chroma-center")){if(center) bad=true;center=true;}
        else if(!strcmp(argv[i],"--chroma-left")){if(left) bad=true;left=true;}
        else if(!strcmp(argv[i],"--half-only")){if(half_only)bad=true;half_only=true;}
        else if(!strcmp(argv[i],"--padded-i420")){if(padded)bad=true;padded=true;}
        else if(!strcmp(argv[i],"--luma-gamma-08")){if(gamma) bad=true;gamma=true;}
#ifdef RVL_PYRAMID_TEST_ENGINE
        else if(!strcmp(argv[i],"--engine") && !exe && i+1<argc) exe=argv[++i];
#endif
        else if(!strcmp(argv[i],"--input") && !source && i+1<argc) source=argv[++i];
        else if(!strcmp(argv[i],"--output-dir") && !target && i+1<argc) target=argv[++i];
        else bad=true;
    }
    if(bad || (half_only && !left) || center==left || (left && (!padded || gamma)) || !source || !*source || !target || !*target || (exe && !*exe)) return result(json,usage,0);
    gamma_enabled=gamma;padded_enabled=padded;left_enabled=left;
    if(!cpu_ready())return result(json,platform,0);
    char sibling[PATH_MAX];
    if(!exe){
        if(!adjacent_engine(sibling,gamma,padded,left))return result(json,engine_fail,0);
        exe=sibling;
    }
    const char *slash=strrchr(target,'/'),*leaf=slash ? slash+1 : target;
    if(!*leaf || !strcmp(leaf,".") || !strcmp(leaf,"..") || strlen(leaf)>NAME_MAX) return result(json,usage,0);

    sigset_t watched,previous,worker_mask;
    sigemptyset(&watched);
    sigaddset(&watched,SIGINT);sigaddset(&watched,SIGTERM);sigaddset(&watched,SIGHUP);sigaddset(&watched,SIGCHLD);
    if(sigprocmask(SIG_BLOCK,&watched,&previous)<0) return result(json,io,0);
    worker_mask=previous;
    sigdelset(&worker_mask,SIGINT);sigdelset(&worker_mask,SIGTERM);sigdelset(&worker_mask,SIGHUP);sigdelset(&worker_mask,SIGCHLD);
    /* Restore normal wait semantics even when the calling shell ignored SIGCHLD. */
    struct sigaction chld={.sa_handler=SIG_DFL};
    sigemptyset(&chld.sa_mask);
    if(sigaction(SIGCHLD,&chld,NULL)<0) return result(json,io,0);

    int rc=io,input=-1,dir=-1,stage=-1,out1=-1,out2=-1,fp[2]={-1,-1};
    int for_header=-1,for_input=-1,for_full=-1,for_small=-1;
    bool staged=false;
    uint64_t frames=0,frame_len=padded?UINT64_C(13271040):input_len;
    char draft[96];
    const char *draft_leaf=NULL;
    struct stat initial,final,dst;
    input=trusted_open(source,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
    if(input<0 || fstat(input,&initial)<0) goto done;
    if(!S_ISREG(initial.st_mode) || initial.st_size<0 || (uint64_t)initial.st_size%frame_len ||
       (padded && ((uint64_t)initial.st_size<frame_len || (uint64_t)initial.st_size/frame_len>240))){
        rc=geometry;goto done;
    }
    frames=(uint64_t)initial.st_size/frame_len;
    char *parent=slash ? strndup(target,slash==target ? 1 : (size_t)(slash-target)) : strdup(".");
    if(!parent) goto done;
    dir=trusted_open(parent,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    free(parent);
    if(dir<0) goto done;
    if(fstatat(dir,leaf,&dst,AT_SYMLINK_NOFOLLOW)==0){rc=exists;goto done;}
    if(errno!=ENOENT) goto done;
    int n=snprintf(draft,sizeof(draft),"/proc/self/fd/%d/.rvl-pyramid.XXXXXX",dir);
    if(n<0 || (size_t)n>=sizeof(draft) || !mkdtemp(draft)) goto done;
    staged=true; draft_leaf=strrchr(draft,'/')+1;
    stage=openat(dir,draft_leaf,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(stage<0) goto done;
    out1=openat(stage,full_name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    if(!half_only)out2=openat(stage,small_name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    if(out1<0 || (!half_only&&out2<0)) goto done;
#ifdef RVL_TEST_PREALLOC
    // These lengths cannot exceed the validated signed input file length.
    if(!reserve_without_changing_length(out1,(off_t)(frames*full_len)) ||
       (!half_only&&!reserve_without_changing_length(out2,(off_t)(frames*small_len)))) goto done;
#endif
    if(pipe2(fp,O_CLOEXEC)<0) goto done;
    const uint8_t header[8]={'M','V','2','F',0,15,112,8};
    if(!write_all(fp[1],header,sizeof(header))) goto done;
    close(fp[1]);fp[1]=-1;
    /* High duplicates guarantee all four dup2 sources remain disjoint from the targets. */
    for_header=fcntl(fp[0],F_DUPFD_CLOEXEC,10);
    for_input=fcntl(input,F_DUPFD_CLOEXEC,10);
    for_full=fcntl(out1,F_DUPFD_CLOEXEC,10);
    if(!half_only)for_small=fcntl(out2,F_DUPFD_CLOEXEC,10);
    if(for_header<0 || for_input<0 || for_full<0 || (!half_only&&for_small<0)) goto done;
    if(pending_stop(&watched)){rc=cancelled;goto done;}
    const pid_t parent_pid=getpid();
    if(padded){
        cpu_set_t available;
        if(sched_getaffinity(0,sizeof(available),&available)<0)goto done;
        unsigned count=(unsigned)CPU_COUNT(&available);
        if(!count)goto done;
        workers_used=count<4?count:4;
        if(frames<workers_used)workers_used=(unsigned)frames;
        pid_t pids[4]={0};
        for(unsigned j=0;j<workers_used;j++){
            if(pending_stop(&watched)){cancel_group(pids);rc=cancelled;goto done;}
            uint64_t first=frames*j/workers_used,last=frames*(j+1)/workers_used;
            char start_env[32],count_env[32];
            int a=snprintf(start_env,sizeof(start_env),"RVL_RAW_FIRST=%" PRIu64,first);
            int b=snprintf(count_env,sizeof(count_env),"RVL_RAW_COUNT=%" PRIu64,last-first);
            if(a<0||b<0||(size_t)a>=sizeof(start_env)||(size_t)b>=sizeof(count_env)){
                cancel_group(pids);goto done;
            }
            pid_t child=fork();
            if(child<0){cancel_group(pids);goto done;}
            if(!child){
                if(prctl(PR_SET_PDEATHSIG,SIGKILL)<0||getppid()!=parent_pid)_exit(126);
                signal(SIGPIPE,SIG_DFL);
                if(dup2(for_header,STDIN_FILENO)<0||dup2(for_full,STDOUT_FILENO)<0||
                   dup2(for_input,3)<0||(!half_only&&dup2(for_small,4)<0)||
                   sigprocmask(SIG_SETMASK,&worker_mask,NULL)<0||
                   syscall(SYS_close_range,half_only?4U:5U,~0U,0U)<0)_exit(126);
                char *const cmd[]={(char *)exe,NULL};
                char *const env[]={"LC_ALL=C",start_env,count_env,NULL};
                execve(exe,cmd,env);_exit(126);
            }
            pids[j]=child;
        }
        rc=await_group(pids,&watched);
    }else{
        pid_t pid=fork();
        if(pid<0) goto done;
        if(pid==0){
            if(prctl(PR_SET_PDEATHSIG,SIGKILL)<0 || getppid()!=parent_pid) _exit(126);
            signal(SIGPIPE,SIG_DFL);
            if(dup2(for_header,STDIN_FILENO)<0 || dup2(for_full,STDOUT_FILENO)<0 ||
               dup2(for_input,3)<0 || dup2(for_small,4)<0 || sigprocmask(SIG_SETMASK,&worker_mask,NULL)<0) _exit(126);
            char *const cmd[]={(char *)exe,NULL};
            if(syscall(SYS_close_range,5U,~0U,0U)<0)_exit(126);
            char *const env[]={"LC_ALL=C",NULL};
            execve(exe,cmd,env); _exit(126);
        }
        rc=await_engine(pid,&watched);
    }
    close(for_header); close(for_input); close(for_full); if(for_small>=0)close(for_small);
    for_header=for_input=for_full=for_small=-1;
    close(fp[0]); fp[0]=-1;
    if(rc) goto done;
    if(fstat(input,&final)<0 || !same_input(&initial,&final) ||
       !length_is(out1,frames*full_len) || (!half_only&&!length_is(out2,frames*small_len))){rc=engine_fail;goto done;}
    if(!synced(out1)||(!half_only&&!synced(out2))||!synced(stage)){rc=io;goto done;}
    int e1=close(out1),e2=half_only?0:close(out2);
    out1=out2=-1;
    if(e1<0 || e2<0){rc=io;goto done;}
    if(pending_stop(&watched)){rc=cancelled;goto done;}
    if(fstat(input,&final)<0 || !same_input(&initial,&final)){rc=engine_fail;goto done;}
    if(renameat2(dir,draft_leaf,dir,leaf,RENAME_NOREPLACE)<0){rc=errno==EEXIST || errno==ENOTEMPTY ? exists : io;goto done;}
    staged=false;
    committed=true;
    if(!synced(dir)){rc=io;goto done;}
done:
    if(out1>=0) close(out1);
    if(out2>=0) close(out2);
    if(staged){
        if(stage>=0){
            unlinkat(stage,full_name,0);
            if(!half_only)unlinkat(stage,small_name,0);
        }
        if(unlinkat(dir,draft_leaf,AT_REMOVEDIR)<0) fprintf(stderr,"warning: private staging directory could not be removed\n");
    }
    const int fds[]={for_header,for_input,for_full,for_small,fp[0],fp[1],stage,dir,input};
    for(size_t i=0;i<sizeof(fds)/sizeof(fds[0]);i++) if(fds[i]>=0) close(fds[i]);
    return result(json,rc,frames);
}

