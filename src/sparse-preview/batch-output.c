#define _GNU_SOURCE
#include "batch-output.h"
#include "batch-pts.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static int stopped(const volatile sig_atomic_t *flag){return flag&&*flag;}
static int regular_size(int fd,size_t want){
    struct stat st;
    if(fstat(fd,&st)<0)return -errno;
    if(!S_ISREG(st.st_mode)||st.st_size<0||(uint64_t)st.st_size!=want)return -EINVAL;
    return 0;
}
static int transfer(int src,int dest,off_t offset,size_t bytes,const volatile sig_atomic_t *flag){
    unsigned char temp[65536];
    while(bytes){
        if(stopped(flag))return -ECANCELED;
        const size_t attempt=bytes<sizeof temp?bytes:sizeof temp;
        const ssize_t got=pread(src,temp,attempt,offset);
        if(got<0){if(errno==EINTR)continue;return -errno;}
        if(!got)return -EIO;
        for(ssize_t written=0;written<got;){
            if(stopped(flag))return -ECANCELED;
            const ssize_t next=write(dest,temp+written,(size_t)(got-written));
            if(next<0){if(errno==EINTR)continue;return -errno;}
            if(!next)return -EIO;
            written+=next;
        }
        bytes-=(size_t)got;offset+=got;
    }
    return 0;
}
static int write_pts(int dir,const struct rvl_batch_job *j,const uint64_t *pts){
    const int fd=openat(dir,"pts.json",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return -errno;
    FILE *f=fdopen(fd,"w");
    if(!f){const int rc=-errno;close(fd);return rc;}
    int rc=0;
    if(fputs("{\"time_base\":\"1/12288\",\"pts\":[",f)==EOF)rc=-EIO;
    for(unsigned i=0;i<j->count&&rc==0;i++)
        if(fprintf(f,"%s%"PRIu64,i?",":"",pts[j->slot[i]])<0)rc=-EIO;
    if(rc==0&&(fputs("]}\n",f)==EOF||fflush(f)==EOF||fsync(fd)<0))rc=-EIO;
    if(fclose(f)==EOF&&rc==0)rc=-EIO;
    return rc;
}
static int name_ok(const char *name){
    for(unsigned j=0;j<=RVL_BATCH_NAME_MAX;j++){
        const unsigned char c=(unsigned char)name[j];
        if(!c)return j>0;
        const int alnum=(c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9');
        if(!alnum&&!(j&&(c=='_'||c=='-')))return 0;
    }
    return 0;
}
int rvl_batch_scatter(int stage,int raw,const struct rvl_batch_plan *p,const uint64_t *provided,
                      size_t frame,const volatile sig_atomic_t *flag){
    if(stopped(flag))return -ECANCELED;
    if(stage<0||raw<0||!p||!provided||!frame||frame>3110400||!p->count||p->count>RVL_BATCH_MAX_JOBS||
       !p->unique_count||p->unique_count>RVL_BATCH_MAX_TIMES)return -EINVAL;
    const int size_rc=regular_size(raw,frame*p->unique_count);
    if(size_rc<0)return size_rc;
    uint64_t pts[RVL_BATCH_MAX_TIMES];
    if(rvl_batch_cfr24_targets(p,pts)<0 || memcmp(pts,provided,p->unique_count*sizeof pts[0]))return -EINVAL;
    for(unsigned i=0;i<p->count;i++){
        const struct rvl_batch_job *j=&p->job[i];
        if(!name_ok(j->name)||!j->count||j->count>RVL_BATCH_MAX_TIMES)return -EINVAL;
        for(unsigned k=0;k<i;k++)if(!strcmp(p->job[k].name,j->name))return -EINVAL;
        for(unsigned k=0;k<j->count;k++)if(j->slot[k]>=p->unique_count||(k&&j->slot[k]<=j->slot[k-1]))return -EINVAL;
    }
    for(unsigned i=0;i<p->count;i++){
        if(stopped(flag))return -ECANCELED;
        const struct rvl_batch_job *j=&p->job[i];
        if(mkdirat(stage,j->name,0700)<0)return -errno;
        const int d=openat(stage,j->name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(d<0)return -errno;
        const int out=openat(d,"out.1080",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(out<0){const int rc=-errno;close(d);return rc;}
        int rc=0;
        for(unsigned k=0;k<j->count&&rc==0;k++)
            rc=transfer(raw,out,(off_t)(frame*j->slot[k]),frame,flag);
        if(rc==0&&fsync(out)<0)rc=-errno;
        if(close(out)<0&&rc==0)rc=-errno;
        if(rc==0&&stopped(flag))rc=-ECANCELED;
        if(rc==0)rc=write_pts(d,j,pts);
        if(rc==0&&fsync(d)<0)rc=-errno;
        if(close(d)<0&&rc==0)rc=-errno;
        if(rc<0)return rc;
    }
    return stopped(flag)?-ECANCELED:0;
}
