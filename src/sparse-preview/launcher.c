#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/random.h>
#include <sys/prctl.h>
#include <sys/file.h>
#include <poll.h>
#include <sys/resource.h>
#include <time.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "native-gop-command.h"

#ifndef RENAME_NOREPLACE
#define RENAME_NOREPLACE (1U)
#endif
#ifndef RVL_WORKER_BUDGET_MS
#define RVL_WORKER_BUDGET_MS 90000
#endif
static volatile sig_atomic_t child_pid, interrupted;
static void interrupt_child(int sig)
{
    interrupted=sig;
    if(child_pid>0)kill((pid_t)child_pid,sig);
}
static int err(const char *reason)
{
    fprintf(stderr,"{\"ok\":false,\"error\":\"%s\"}\n",reason);
    return 2;
}
static int dup_high(int fd)
{
    if(fd<0)return -1;
    int high=fcntl(fd,F_DUPFD_CLOEXEC,10);
    close(fd);
    return high;
}
static int make_file(int dir,const char *path)
{
    return dup_high(openat(dir,path,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));
}
static int parse_times(const char *src)
{
    if(!src||!*src||strlen(src)>2048)return 0;
    int n=0;
    do {
        if(*src<'0'||*src>'9')return 0;
        while(*src>='0'&&*src<='9')src++;
        if(*src++!='/')return 0;
        if(*src<'0'||*src>'9')return 0;
        while(*src>='0'&&*src<='9')src++;
        if(++n>32)return 0;
        if(!*src)break;
        if(*src++!=',' || !*src)return 0;
    }while(*src);
    return n;
}
static int stage_name(char name[64],int dir)
{
    for(int attempt=0;attempt<32;attempt++){
        uint64_t entropy;
        ssize_t rc=getrandom(&entropy,sizeof(entropy),0);
        if(rc!=(ssize_t)sizeof(entropy))return -1;
        if(snprintf(name,64,".rvl-stage-%016"PRIx64,entropy)>=64)return -1;
        if(mkdirat(dir,name,0700)==0)return 0;
        if(errno!=EEXIST)return -1;
    }
    return -1;
}
static int clamp_limit(int resource,rlim_t soft,rlim_t hard)
{
    struct rlimit have;
    if(getrlimit(resource,&have)<0)return -1;
    if(hard>have.rlim_max)hard=have.rlim_max;
    if(soft>hard)soft=hard;
    if(soft>have.rlim_cur)soft=have.rlim_cur;
    const struct rlimit cap={soft,hard};
    return setrlimit(resource,&cap);
}
static int child_budget(void)
{
    return prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0) ||
      clamp_limit(RLIMIT_AS,UINT64_C(2147483648),UINT64_C(2147483648)) ||
      clamp_limit(RLIMIT_FSIZE,UINT64_C(134217728),UINT64_C(134217728)) ||
      clamp_limit(RLIMIT_CPU,90,95) || clamp_limit(RLIMIT_CORE,0,0) ||
      clamp_limit(RLIMIT_NOFILE,64,64);
}
static int64_t millis(void)
{
    struct timespec ts;
    if(clock_gettime(CLOCK_MONOTONIC,&ts)<0)return -1;
    return (int64_t)ts.tv_sec*1000+ts.tv_nsec/1000000;
}
static int record(int fd,const char *p,size_t n)
{
    while(n){
        ssize_t k=write(fd,p,n);
        if(k<0&&errno==EINTR)continue;
        if(k<=0)return -1;
        n-=(size_t)k;p+=k;
    }
    return 0;
}
static const char *monitor(pid_t pid,int pipefd,int tracefd,int *status)
{
    int64_t t0=millis(), stopping=0, reaped_at=0;
    unsigned total=0;
    const char *issue=t0<0?"clock_error":NULL;
    int eof=0,reaped=0;
    for(;;){
        int64_t now=millis();
        if(now<0){if(!reaped)kill(pid,SIGKILL);return "clock_error";}
        if(interrupted&&!issue)issue="cancelled";
        if(!issue && now-t0>=RVL_WORKER_BUDGET_MS)issue="runtime_budget";
        if(reaped&&!eof&&now-reaped_at>=1500)return issue?issue:"diagnostic_open";
        if(issue&&!stopping&&!reaped){
            kill(pid,SIGTERM);
            stopping=now+1;
        }
        if(stopping&&!reaped&&now-stopping>=2000)kill(pid,SIGKILL);
        if(stopping&&!reaped&&now-stopping>=4000)return issue;
        if(!eof){
            char b[4096];
            ssize_t n=read(pipefd,b,sizeof(b));
            if(n>0){
                if((size_t)n>65536U-total){
                    if(!issue)issue="diagnostic_budget";
                } else if(!issue){
                    if(record(tracefd,b,(size_t)n)<0)issue="diagnostic_write";
                    else total+=(unsigned)n;
                }
            } else if(n==0)eof=1;
            else if(errno!=EINTR&&errno!=EAGAIN){
                if(!issue)issue="diagnostic_read";
                eof=1;
            }
        }
        if(!reaped){
            pid_t w=waitpid(pid,status,WNOHANG);
            if(w==pid){reaped=1;reaped_at=now;}
            else if(w<0&&errno!=EINTR)return issue?issue:"worker_reap";
        }
        if(reaped&&eof)return issue;
        struct pollfd item={pipefd,POLLIN,0};
        if(poll(eof?NULL:&item,eof?0:1,40)<0&&errno!=EINTR&&!issue)issue="worker_poll";
    }
}
static int decimal_field(const char **at,const char *prefix,uint64_t cap,uint64_t *out)
{
    size_t len=strlen(prefix);
    const char *p=*at;
    if(strncmp(p,prefix,len))return -1;
    p+=len;
    if(*p<'0'||*p>'9')return -1;
    uint64_t value=0;
    do {
        unsigned digit=(unsigned)(*p-'0');
        if(digit>cap || value>(cap-digit)/10)return -1;
        value=value*10+digit;
        p++;
    } while(*p>='0'&&*p<='9');
    *at=p;*out=value;
    return 0;
}
static int pts_manifest(int trace,int out,int count)
{
    int tr=dup(trace), j=dup(out);
    if(tr<0||j<0){if(tr>=0)close(tr);if(j>=0)close(j);return -1;}
    FILE *in=fdopen(tr,"r"),*json=fdopen(j,"w");
    if(!in||!json){if(in)fclose(in);else close(tr);if(json)fclose(json);else close(j);return -1;}
    if(lseek(trace,0,SEEK_SET)<0){fclose(in);fclose(json);return -1;}
    char line[512];
    unsigned n=0,tbn=0,tbd=0;
    int64_t tick[32];
    int good=1;
    while(fgets(line,sizeof(line),in)){
        if(strncmp(line,"RVL_PREVIEW row=",16))continue;
        uint64_t row,tn,td,pt;
        const char *at=line;
        if(decimal_field(&at,"RVL_PREVIEW row=",31,&row)<0 ||
           decimal_field(&at," pts=",INT64_MAX,&pt)<0 ||
           decimal_field(&at," tb=",UINT_MAX,&tn)<0 ||
           decimal_field(&at,"/",UINT_MAX,&td)<0 || *at!='\n'||at[1]!=0 ||
           row!=n||n>=32||!tn||!td||
           (n&&(tn!=tbn||td!=tbd||pt<=(uint64_t)tick[n-1]))){good=0;break;}
        tick[n++]=(int64_t)pt;tbn=(unsigned)tn;tbd=(unsigned)td;
    }
    if(n!=(unsigned)count||ferror(in))good=0;
    if(fclose(in))good=0;
    if(good){
        if(fprintf(json,"{\"time_base\":\"%u/%u\",\"pts\":[",tbn,tbd)<0)good=0;
        for(unsigned i=0;i<n;i++)if(fprintf(json,"%s%"PRId64,i?",":"",tick[i])<0)good=0;
        if(fputs("]}\n",json)==EOF)good=0;
    }
    if(fclose(json))good=0;
    return good?0:-1;
}
#include "batch-cli.h"
#include "session-cli.h"
int main(int argc,char **argv)
{
    if(argc>=2&&!strcmp(argv[1],"batch"))return rvl_batch_main(argc-1,argv+1);
    if(argc>=2&&!strcmp(argv[1],"session"))return rvl_session_main(argc-1,argv+1);
    if(argc==2&&!strcmp(argv[1],"--help")){
        puts("rvl-preview --input FILE --times NUM/DEN[,NUM/DEN] --output-dir NEW_DIRECTORY [--chroma center|left] [--outputs 1080|dual] [--parallel 4] [--decode-mode standard|cfr24]");
        puts("See rvl-preview batch --help or rvl-preview session --help for exact multi-request modes.");
        puts("cfr24 is opt-in and requires --parallel 4; otherwise supported, ineligible inputs use standard decode.");
        puts("Linux AVX2 preview for progressive 4K H.264 MP4; CENTER is default, LEFT requires --chroma left and explicit BT.709 limited range. No chroma conversion.");
        return 0;
    }
    if(argc==2&&!strcmp(argv[1],"--version")){
        puts("rvl-preview 0.1.0-alpha.14 (Linux indexed preview CLI)");
        return 0;
    }
    const char *source=NULL,*times=NULL,*dest=NULL,*chroma=NULL,*outputs=NULL,*parallel=NULL,*decode_mode=NULL;
    if(argc!=7&&argc!=9&&argc!=11&&argc!=13&&argc!=15)return err("arguments");
    for(int i=1;i<argc;i+=2){
        if(!strcmp(argv[i],"--input")&&!source)source=argv[i+1];
        else if(!strcmp(argv[i],"--times")&&!times)times=argv[i+1];
        else if(!strcmp(argv[i],"--output-dir")&&!dest)dest=argv[i+1];
        else if(!strcmp(argv[i],"--chroma")&&!chroma)chroma=argv[i+1];
        else if(!strcmp(argv[i],"--outputs")&&!outputs)outputs=argv[i+1];
        else if(!strcmp(argv[i],"--parallel")&&!parallel)parallel=argv[i+1];
        else if(!strcmp(argv[i],"--decode-mode")&&!decode_mode)decode_mode=argv[i+1];
        else return err("arguments");
    }
    if(chroma&&strcmp(chroma,"center")&&strcmp(chroma,"left"))return err("arguments");
    if(outputs&&strcmp(outputs,"dual")&&strcmp(outputs,"1080"))return err("arguments");
    if(parallel&&strcmp(parallel,"4"))return err("arguments");
    const int use_cfr24=decode_mode&&!strcmp(decode_mode,"cfr24");
    if((decode_mode&&!use_cfr24&&strcmp(decode_mode,"standard"))||(use_cfr24&&!parallel))return err("arguments");
    const int single=outputs&&!strcmp(outputs,"1080");
    const char *decode_threads=chroma&&!strcmp(chroma,"left")?"4":"3";
    int count=parse_times(times);
    if(!source||!dest||!*dest||!count||strlen(dest)>=PATH_MAX)return err("arguments");
    char bin[PATH_MAX],index[PATH_MAX],path[PATH_MAX],stage[64]="";
    ssize_t n=readlink("/proc/self/exe",bin,sizeof(bin)-1);
    if(n<=0||n>=(ssize_t)sizeof(bin)-1)return err("runtime_path");
    bin[n]='\0';char *s=strrchr(bin,'/');
    if(!s)return err("runtime_path");
    *(s+1)='\0';
    if(strlen(bin)+sizeof("rvl-preview-core")>=sizeof(bin))return err("runtime_path");
    if(strlen(bin)+sizeof("rvl-preview-index")>=sizeof(index))return err("runtime_path");
    strcpy(index,bin);strcat(index,"rvl-preview-index");
    strcat(bin,"rvl-preview-core");
    strcpy(path,dest); s=strrchr(path,'/');
    const char *name=s?s+1:path;
    if(!*name||!strcmp(name,".")||!strcmp(name,".."))return err("bad_output_name");
    if(s)*s='\0';
    const char *parent=s?(*path?path:"/"):".";
    int dir=-1,stage_fd=-1,fd=-1,high=-1,low=-1,j=-1,trace=-1;
    int result=2,staged=0,saved_errno=0,pipe_in=-1,pipe_out=-1;
    enum rvl_decode_route route=RVL_ROUTE_STANDARD;
    const char *why="unexpected";
    struct stat st={0}, input_before={0};
    dir=dup_high(open(parent,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));
    if(dir<0){why="output_parent";goto done;}
    if(fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)==0){why="output_exists";goto done;}
    if(errno!=ENOENT){why="output_access";goto done;}
    fd=dup_high(open(source,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
    if(fd<0||fstat(fd,&st)<0||!S_ISREG(st.st_mode)||st.st_size<=0||st.st_size>INT64_C(1073741824)){
        why="input_file";goto done;
    }
    struct sigaction act={0};act.sa_handler=interrupt_child;
    if(sigemptyset(&act.sa_mask)<0||sigaction(SIGINT,&act,NULL)<0||sigaction(SIGTERM,&act,NULL)<0){
        why="signal_setup";goto done;
    }
    struct sigaction clean={0};
    sigset_t restore;
    clean.sa_handler=SIG_DFL; sigemptyset(&clean.sa_mask);
    sigemptyset(&restore); sigaddset(&restore,SIGTERM); sigaddset(&restore,SIGINT);
    if(sigaction(SIGCHLD,&clean,NULL)<0 || sigprocmask(SIG_UNBLOCK,&restore,NULL)<0){
        why="signal_setup";goto done;
    }
    if(interrupted){why="cancelled";goto done;}
    if(flock(fd,LOCK_SH|LOCK_NB)<0){why="input_busy";goto done;}
    if(fstat(fd,&input_before)<0 || input_before.st_dev!=st.st_dev || input_before.st_ino!=st.st_ino ||
       !S_ISREG(input_before.st_mode) || input_before.st_size<=0 ||
       input_before.st_size>INT64_C(1073741824)){
        why="input_changed";goto done;
    }
    if(stage_name(stage,dir)<0){why="staging";goto done;}
    staged=1;
    stage_fd=dup_high(openat(dir,stage,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC));
    if(stage_fd<0){why="staging";goto done;}
    high=make_file(stage_fd,"out.1080");
    if(!single)low=make_file(stage_fd,"out.540");
    trace=make_file(stage_fd,"trace.tmp");j=make_file(stage_fd,"pts.json");
    if(high<0||(!single&&low<0)||trace<0||j<0){why="output_access";goto done;}
    if(parallel){
        int pool=rvl_pool_write(index,bin,times,stage_fd,fd,high,low,j,
                                chroma&&!strcmp(chroma,"left"),!single,use_cfr24,&interrupted,&route);
        if(pool<0){
            why=interrupted?"cancelled":pool==-ETIMEDOUT?"worker_timeout":pool==-EFBIG?"worker_log_limit":"pool_validation";
            goto done;
        }
        goto validate_output;
    }
    sigset_t mask,original;
    sigemptyset(&mask);sigaddset(&mask,SIGINT);sigaddset(&mask,SIGTERM);
    if(sigprocmask(SIG_BLOCK,&mask,&original)<0){why="signal_setup";goto done;}
    if(interrupted){
        sigprocmask(SIG_SETMASK,&original,NULL);why="cancelled";goto done;
    }
    int pipe_pair[2];
    if(pipe2(pipe_pair,O_CLOEXEC)<0){
        sigprocmask(SIG_SETMASK,&original,NULL);why="worker_pipe";goto done;
    }
    pipe_in=dup_high(pipe_pair[0]);pipe_out=dup_high(pipe_pair[1]);
    if(pipe_in<0||pipe_out<0||fcntl(pipe_in,F_SETFL,O_NONBLOCK)<0){
        sigprocmask(SIG_SETMASK,&original,NULL);why="worker_pipe";goto done;
    }
    const pid_t parent_pid=getpid();
    pid_t pid=fork();
    if(pid==0){
        signal(SIGINT,SIG_DFL);signal(SIGTERM,SIG_DFL);
        if(prctl(PR_SET_PDEATHSIG,SIGTERM) || getppid()!=parent_pid)_exit(127);
        sigprocmask(SIG_SETMASK,&original,NULL);
        if(single)close(4);
        if(child_budget()||dup2(fd,3)<0||dup2(high,1)<0||(!single&&dup2(low,4)<0)||dup2(pipe_out,2)<0||
           clearenv()||setenv("LC_ALL","C",1)||setenv("RVL_INPUT","/proc/self/fd/3",1)||
           setenv("RVL_ALLOW_DUAL_4K","1",1)||setenv("RVL_MAX_FRAMES","600",1)||
           setenv("RVL_PREVIEW_CHROMA",chroma?chroma:"center",1)||
           setenv("RVL_PREVIEW_OUTPUT",single?"1080":"dual",1)||
           setenv("RVL_DECODE_THREADS",decode_threads,1)||setenv("RVL_DECODE_THREAD_MODE","hybrid",1)||
           setenv("RVL_PREVIEW_INDEX_SELF","1",1)||setenv("RVL_PREVIEW_TRACE","1",1)||
           setenv("RVL_PREVIEW_TIMES",times,1))_exit(127);
        execl(bin,bin,(char*)NULL);
        _exit(127);
    }
    close(pipe_out);pipe_out=-1;
    if(pid>0)child_pid=(sig_atomic_t)pid;
    if(sigprocmask(SIG_SETMASK,&original,NULL)<0 && pid>0)kill(pid,SIGTERM);
    if(pid<0){why="worker_start";goto done;}
    int status=0;
    const char *watch=monitor(pid,pipe_in,trace,&status);
    child_pid=0;
    if(watch){why=watch;goto done;}
    if(interrupted){why="cancelled";goto done;}
    if(WIFSIGNALED(status)){why="worker_terminated";goto done;}
    if(!WIFEXITED(status)){why="worker_failed";goto done;}
    switch(WEXITSTATUS(status)){
      case 0:break;
      case 2:why="input_or_request_unsupported";goto done;
      case 3:case 4:why="media_or_seek_validation";goto done;
      case 5:case 6:why="output_worker_failure";goto done;
      case 127:why="worker_setup";goto done;
      default:why="worker_failed";goto done;
    }
validate_output:;
    struct stat a,b;
    if(fstat(high,&a)<0||a.st_size!=(off_t)count*3110400||
       (!single&&(fstat(low,&b)<0||b.st_size!=(off_t)count*777600))||(!parallel&&pts_manifest(trace,j,count)<0)){
        why="output_validation";goto done;
    }
    if(unlinkat(stage_fd,"trace.tmp",0)<0||fsync(high)||(!single&&fsync(low))||fsync(j)||fsync(stage_fd)){
        why="output_sync";goto done;
    }
    if(fstat(fd,&st)<0 || st.st_dev!=input_before.st_dev || st.st_ino!=input_before.st_ino ||
       st.st_size!=input_before.st_size || st.st_mtim.tv_sec!=input_before.st_mtim.tv_sec ||
       st.st_mtim.tv_nsec!=input_before.st_mtim.tv_nsec || st.st_ctim.tv_sec!=input_before.st_ctim.tv_sec ||
       st.st_ctim.tv_nsec!=input_before.st_ctim.tv_nsec){
        why="input_changed";goto done;
    }
    if(interrupted){why="cancelled";goto done;}
    // Final rename is the commit/cancellation boundary. An output report
    // transport failure does not roll back the published directory.
    if(syscall(SYS_renameat2,dir,stage,dir,name,RENAME_NOREPLACE)<0){
        saved_errno=errno;why=saved_errno==EEXIST?"output_exists":"output_publish";goto done;
    }
    staged=0;result=0;
done:
    if(staged&&dir>=0){
        if(stage_fd>=0){
            unlinkat(stage_fd,"out.1080",0);unlinkat(stage_fd,"out.540",0);
            unlinkat(stage_fd,"pts.json",0);unlinkat(stage_fd,"trace.tmp",0);
        }
        unlinkat(dir,stage,AT_REMOVEDIR);
    }
    const int fds[]={pipe_in,pipe_out,trace,j,high,low,fd,stage_fd,dir};
    for(size_t i=0;i<sizeof(fds)/sizeof(fds[0]);i++)if(fds[i]>=0)close(fds[i]);
    if(result)return err(why);
    signal(SIGPIPE,SIG_IGN);
    const char *files=single?"\"out.1080\",\"pts.json\"":"\"out.1080\",\"out.540\",\"pts.json\"";
    const char *r=route==RVL_ROUTE_CFR24?"cfr24":route==RVL_ROUTE_INELIGIBLE?"standard_ineligible":
                  route==RVL_ROUTE_RETRIED?"standard_retried":"standard";
    int printed=use_cfr24?printf("{\"ok\":true,\"frames\":%d,\"files\":[%s],\"decode_route\":\"%s\"}\n",count,files,r):
                         printf("{\"ok\":true,\"frames\":%d,\"files\":[%s]}\n",count,files);
    if(printed<0||
       fflush(stdout)==EOF){
        fprintf(stderr,"{\"ok\":false,\"error\":\"report_delivery\",\"output_committed\":true}\n");
        return 3;
    }
    return 0;
}
