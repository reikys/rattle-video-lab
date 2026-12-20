/* Private direct-input/LUT/4K CENTER box Linux CLI; pixel operations run in the adjacent Rattle executable. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef RVL_VERSION
#define RVL_VERSION "development candidate"
#endif

static const char *const names[] = {NULL,NULL,"invalid_usage","unsupported_input","output_exists","io_error","processing_failed","report_delivery_failed","unsupported_cpu"};
struct args { const char *input,*output,*lut; unsigned w,h; bool json,range_full,box2_center,box2_left; };
static void quoted(FILE *f,const char *s) {
    if(!s){fputs("null",f);return;}
    fputc('"',f);
    for(const unsigned char *p=(const unsigned char *)s;*p;p++){
        if(*p=='"'||*p=='\\'){fputc('\\',f);fputc(*p,f);}
        else if(*p<32)fprintf(f,"\\u%04x",(unsigned)*p);
        else fputc(*p,f);
    }
    fputc('"',f);
}
static bool utf8(const char *s){
    const unsigned char *p=(const unsigned char *)s;
    while(*p){
        unsigned c=*p++, n=0, lo=128, hi=191;
        if(c<128)continue;
        if(c>=194&&c<=223)n=1;
        else if(c>=224&&c<=239){n=2;if(c==224)lo=160;if(c==237)hi=159;}
        else if(c>=240&&c<=244){n=3;if(c==240)lo=144;if(c==244)hi=143;}
        else return false;
        if(*p<lo||*p>hi)return false;
        ++p;
        for(unsigned i=1;i<n;i++){if(*p<128||*p>191)return false;++p;}
    }
    return true;
}
static double clock_ms(void){
    struct timespec t;
    return clock_gettime(CLOCK_MONOTONIC,&t)==0 ? t.tv_sec*1000.0+t.tv_nsec/1000000.0 : -1.0;
}
static int reply(const struct args *a,int code,const char *msg,const char *fix,uint64_t frames,double started) {
    const bool raw=a->output&&strcmp(a->output,"-")==0;
    if(a->json){
        FILE *f=raw?stderr:stdout;
        double end=clock_ms();
        fputs("{\"schema_version\":1,\"status\":",f);quoted(f,code?"error":"ok");
        fputs(",\"output\":",f);quoted(f,code?NULL:(raw?"stdout":a->output));
        if(code)fputs(",\"frames\":null",f);
        else fprintf(f,",\"frames\":%" PRIu64,frames);
        if(started<0||end<started)fputs(",\"elapsed_ms\":null",f);
        else fprintf(f,",\"elapsed_ms\":%.3f",end-started);
        if(a->box2_left){fputs(",\"chroma_location\":",f);quoted(f,code?NULL:"left");}
        if(code){
            fputs(",\"error\":{\"code\":",f);quoted(f,names[code]);
            fputs(",\"message\":",f);quoted(f,msg);
            fputs(",\"remediation\":",f);quoted(f,fix);fputc('}',f);
        } else fputs(",\"error\":null",f);
        fputs("}\n",f);
        if(fflush(f)==EOF || ferror(f)) {
            if(f!=stderr)fprintf(stderr,"report_delivery_failed: JSON could not be delivered. Verify the output separately.\n");
            return 7;
        }
    }else if(code)fprintf(stderr,"%s: %s %s\n",names[code],msg,fix);
    return code;
}
static bool uval(const char *s,unsigned *ret){
    if(!*s)return false;
    unsigned v=0;
    for(;*s;s++){if(*s<'0'||*s>'9'||v>100000)return false;v=v*10+(unsigned)(*s-'0');}
    *ret=v;return true;
}
static bool all_write(int fd,const void *buf,size_t n){
    const uint8_t *p=buf;
    while(n){ssize_t w=write(fd,p,n);if(w<0&&errno==EINTR)continue;if(w<=0)return false;p+=w;n-=(size_t)w;}
    return true;
}
/* LUT is a 256-byte regular file only. Avoid consuming from streams or
   devices; read at most 257 bytes and require EOF at exactly 256. */
static int load_lut(const char *path,uint8_t table[256]){
    int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
    if(fd<0) return 5;
    struct stat before,after;
    int code=0;
    if(fstat(fd,&before)<0) code=5;
    else if(!S_ISREG(before.st_mode) || before.st_size!=256) code=3;
    size_t used=0;
    while(!code && used<256){
        ssize_t n=read(fd,table+used,256-used);
        if(n<0 && errno==EINTR) continue;
        if(n<=0){code=n==0?3:5;break;}
        used+=(size_t)n;
    }
    if(!code){
        uint8_t extra;
        ssize_t n;
        do {n=read(fd,&extra,1);} while(n<0 && errno==EINTR);
        if(n!=0) code=n>0?3:5;
    }
    if(!code && (fstat(fd,&after)<0 || before.st_size!=after.st_size ||
                  before.st_mtim.tv_sec!=after.st_mtim.tv_sec || before.st_mtim.tv_nsec!=after.st_mtim.tv_nsec ||
                  before.st_ctim.tv_sec!=after.st_ctim.tv_sec || before.st_ctim.tv_nsec!=after.st_ctim.tv_nsec))
        code=5;
    if(close(fd)<0 && !code) code=5;
    return code;
}
static bool engine_path(char dst[PATH_MAX]){
    ssize_t n=readlink("/proc/self/exe",dst,PATH_MAX-1);
    if(n<0||n>=PATH_MAX-1)return false;
    dst[n]=0;
    char *p=strrchr(dst,'/');
    const char name[]="rvl-native-core";
    if(!p||(size_t)(p-dst)+sizeof(name)+1>PATH_MAX)return false;
    memcpy(p+1,name,sizeof(name));
    return true;
}
/* Hold the intended output directory and keep unpublished bytes nameless.
   The final link comes from the validated open descriptor, never a temporary name. */
static int output_slot(const char *path,int *dirfd,int *fd,const char **leaf) {
    const char *slash=strrchr(path,'/');
    *leaf=slash?slash+1:path;
    if(!**leaf || !strcmp(*leaf,".") || !strcmp(*leaf,"..") || strlen(*leaf)>NAME_MAX)return 2;
    char *parent=slash?strndup(path,slash==path?1:(size_t)(slash-path)):strdup(".");
    if(!parent)return 5;
    *dirfd=open(parent,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    free(parent);
    if(*dirfd<0)return 5;
    struct stat existing;
    if(fstatat(*dirfd,*leaf,&existing,AT_SYMLINK_NOFOLLOW)==0)return 4;
    if(errno!=ENOENT)return 5;
    *fd=openat(*dirfd,".",O_TMPFILE|O_WRONLY|O_CLOEXEC,0600);
    return *fd<0?5:0;
}
static int publish_from_fd(int dirfd,int fd,const char *leaf) {
    char source[64];
    int len=snprintf(source,sizeof(source),"/proc/self/fd/%d",fd);
    if(len<0 || (size_t)len>=sizeof(source))return 5;
    if(linkat(AT_FDCWD,source,dirfd,leaf,AT_SYMLINK_FOLLOW)<0)return errno==EEXIST?4:5;
    return 0;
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

int main(int argc,char *const argv[]){
    signal(SIGPIPE,SIG_IGN);
    if(argc==2&&!strcmp(argv[1],"--version")){puts("Rattle Video Lab " RVL_VERSION);return 0;}
    if(argc==2&&!strcmp(argv[1],"--help")){
        puts("Rattle Video Lab " RVL_VERSION "\n"
             "Usage: rattle-video-lab --input FILE --output FILE|- --width N --height N [--json]\n"
             "Default: packed 8-bit I420 to NV12; even size up to 1920x1080.\n"
             "Optional: --box2-center. Exactly 3840x2160 packed 8-bit CENTER I420 to 1920x1080 CENTER I420.\n"
             "Optional: --box2-left. Fixed 3840x2160 limited BT.709 LEFT I420 to 1920x1080 LEFT I420.\n"
             "LEFT reproduces the pinned FFmpeg 9.1 x86 SWS_AREA profile; not its portable reference.\n"
             "These flags declare chroma siting; raw input carries no metadata. No LUT in box modes.\n"
             "Optional: --luma-lut FILE --range-full. FILE is exactly 256 bytes; luma only.\n"
             "Range is declared by the caller, not inferable from raw input.\n"
             "Use - for binary stdout. With - and --json, the result is on stderr.\n"
             "Existing files are not overwritten. Output directory must support Linux anonymous files.\n"
             "Exit 7 means the JSON report channel failed; verify output separately.");
        return 0;
    }
    struct args a={0};
    bool bad=false,has_w=false,has_h=false;
    for(int i=1;i<argc;i++){
        const char *arg=argv[i];
        if(!strcmp(arg,"--json")){if(a.json)bad=true;a.json=true;continue;}
        if(!strcmp(arg,"--box2-center")){if(a.box2_center)bad=true;a.box2_center=true;continue;}
        if(!strcmp(arg,"--box2-left")){if(a.box2_left)bad=true;a.box2_left=true;continue;}
        if(!strcmp(arg,"--range-full")){if(a.range_full)bad=true;a.range_full=true;continue;}
        if(i+1>=argc){bad=true;break;}
        if(!strcmp(arg,"--input")&&!a.input)a.input=argv[++i];
        else if(!strcmp(arg,"--output")&&!a.output)a.output=argv[++i];
        else if(!strcmp(arg,"--luma-lut")&&!a.lut)a.lut=argv[++i];
        else if(!strcmp(arg,"--width")&&!has_w){has_w=true;if(!uval(argv[++i],&a.w))bad=true;}
        else if(!strcmp(arg,"--height")&&!has_h){has_h=true;if(!uval(argv[++i],&a.h))bad=true;}
        else bad=true;
    }
    double start=clock_ms();
    if(bad||!a.input||!a.output||!a.w||!a.h||!*a.input||!*a.output||
       (a.json&&(!utf8(a.input)||!utf8(a.output))))
        return reply(&a,2,"Invalid or duplicate command argument.","See --help; use UTF-8 paths with --json.",0,start);
    if(a.box2_center && a.box2_left)
        return reply(&a,2,"Choose exactly one chroma mode.","Select --box2-center or --box2-left, not both.",0,start);
    if(a.box2_center || a.box2_left){
        if(a.lut || a.range_full)
            return reply(&a,2,"Box mode cannot be combined with luma LUT or range options.",
                         "Use one explicit siting flag for resizing, or omit both for NV12.",0,start);
        if(a.w!=3840 || a.h!=2160)
            return reply(&a,3,"Unsupported frame dimensions for box mode.",
                         "Use exactly 3840x2160 packed 8-bit I420 with the declared siting.",0,start);
    } else if(a.w<2||a.h<2||a.w>1920||a.h>1080||(a.w&1)||(a.h&1)) {
        return reply(&a,3,"Unsupported frame dimensions.","Use even dimensions up to 1920x1080.",0,start);
    }
    if((a.lut && (!*a.lut || !a.range_full)) || (a.range_full && !a.lut))
        return reply(&a,2,"Luma LUT and a full-range declaration must be used together.",
                     "Use --luma-lut FILE --range-full together, or omit both.",0,start);
    if(!cpu_ready()) return reply(&a,8,"This Rattle engine requires x86-64-v3 (including AVX2).",
                                  "Use a supported Linux x86-64 host.",0,start);
    uint8_t table[256];
    if(a.lut){
        int lut_code=load_lut(a.lut,table);
        if(lut_code==3) return reply(&a,3,"Luma LUT must be a 256-byte regular file.",
                                     "Supply one byte for each input luma value.",0,start);
        if(lut_code) return reply(&a,5,"Luma LUT could not be read unchanged.",
                                  "Check table path and permissions; do not modify it during conversion.",0,start);
    }
    bool raw=!strcmp(a.output,"-");
    int in=open(a.input,O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    if(in<0)return reply(&a,5,"Input could not be opened.","Check the readable input path.",0,start);
    struct stat st;
    if(fstat(in,&st)<0){close(in);return reply(&a,5,"Could not inspect input.","Check path and permissions.",0,start);}
    const uint64_t frame_bytes=(uint64_t)a.w*a.h*3/2;
    const uint64_t output_frame_bytes=(a.box2_center||a.box2_left)?frame_bytes/4:frame_bytes;
    if(!S_ISREG(st.st_mode)||st.st_size<0||(uint64_t)st.st_size%frame_bytes){
        close(in);return reply(&a,3,"Input must contain complete packed I420 frames in a regular file.","Check format and frame dimensions.",0,start);
    }
    /* Exact frame validation above makes this product no larger than the original file. */
    const uint64_t frames=(uint64_t)st.st_size/frame_bytes;
    const uint64_t expected_output_bytes=frames*output_frame_bytes;
    char engine[PATH_MAX];
    if(!engine_path(engine)||access(engine,X_OK)!=0){
        close(in);return reply(&a,6,"The native Rattle core is not installed.","Use the intact verified release bundle.",0,start);
    }
    int out=STDOUT_FILENO, code=0, fp[2], dirfd=-1;
    const char *leaf=NULL;
    pid_t child=-1;
    const pid_t parent=getpid();
    uint64_t sent=0;
    if(!raw){
        code=output_slot(a.output,&dirfd,&out,&leaf);
        if(code)goto done;
    }
    if(pipe2(fp,O_CLOEXEC)<0){code=5;goto done;}
    child=fork();
    if(child<0){close(fp[0]);close(fp[1]);code=5;goto done;}
    if(child==0){
        if(prctl(PR_SET_PDEATHSIG,SIGTERM)<0 || getppid()!=parent)_exit(126);
        signal(SIGPIPE,SIG_DFL);
        /* Reserve high source FDs before dup2; child fd3 always reads the
           original validated regular input, never a path opened again. */
        int frame_input=fcntl(in,F_DUPFD_CLOEXEC,10);
        int header_input=fcntl(fp[0],F_DUPFD_CLOEXEC,10);
        int frame_output=fcntl(out,F_DUPFD_CLOEXEC,10);
        if(frame_input<0 || header_input<0 || frame_output<0)_exit(126);
        close(fp[1]);
        if(dup2(header_input,STDIN_FILENO)<0 || dup2(frame_output,STDOUT_FILENO)<0 ||
           dup2(frame_input,3)!=3)_exit(126);
        char *const av[]={engine,NULL};execv(engine,av);_exit(126);
    }
    close(fp[0]);
    uint8_t hdr[8]={'N','V','1','F',a.w&255,a.w>>8,a.h&255,a.h>>8};
    if(a.box2_left) memcpy(hdr,"BX2X",4);
    else if(a.box2_center) memcpy(hdr,"BX2F",4);
    else if(a.lut) memcpy(hdr,"LUTF",4);
    if(!all_write(fp[1],hdr,sizeof hdr) || (a.lut && !all_write(fp[1],table,sizeof table)))code=5;
    sent=(uint64_t)st.st_size;
    close(fp[1]);
    int status;
    pid_t waited;
    do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
    if(waited<0||!WIFEXITED(status)||WEXITSTATUS(status)!=0)code=6;
    struct stat end;
    if(fstat(in,&end)<0||end.st_size!=st.st_size||
       end.st_mtim.tv_sec!=st.st_mtim.tv_sec||end.st_mtim.tv_nsec!=st.st_mtim.tv_nsec||
       end.st_ctim.tv_sec!=st.st_ctim.tv_sec||end.st_ctim.tv_nsec!=st.st_ctim.tv_nsec||
       sent!=(uint64_t)st.st_size||sent%frame_bytes)code=5;
done:
    close(in);
    if(!raw){
        struct stat actual;
        if(!code && (out<0 || fstat(out,&actual)<0 || actual.st_size<0 || (uint64_t)actual.st_size!=expected_output_bytes))code=6;
        if(!code)code=publish_from_fd(dirfd,out,leaf);
        if(out>=0 && out!=STDOUT_FILENO)close(out);
        if(dirfd>=0)close(dirfd);
    }
    if(code==2)return reply(&a,2,"Invalid output filename.","Choose a regular filename.",0,start);
    if(code==4)return reply(&a,4,"Output already exists.","Choose a new destination.",0,start);
    if(code==5)return reply(&a,5,"An input or output operation failed.","Check paths, guest filesystem support and permissions. Discard bytes from a failed pipe.",0,start);
    if(code==6)return reply(&a,6,"Native frame processing failed.","Check the bundle and discard any bytes from a failed pipe.",0,start);
    return reply(&a,0,NULL,NULL,frames,start);
}
