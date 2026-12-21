#define _GNU_SOURCE
#include "session-cache.h"
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

/* The wire recipe and source identity are owned by the session coordinator.
 * Here only fixed-size, previously verified CFR24 planes are indexed. */
static int legal_cache(const struct rvl_session_cache *s){
    return s && s->fd>=0 && s->limit>0 && s->limit<=RVL_SESSION_MAX_FRAMES && s->count<=s->limit;
}
static int access_file(int fd,struct stat *s,int need_read,int need_write){
    const int m=fcntl(fd,F_GETFL);
    if(m<0)return -errno;
    if((m&O_PATH)||(need_read&&(m&O_ACCMODE)==O_WRONLY)||
       (need_write&&((m&O_ACCMODE)==O_RDONLY||(m&O_APPEND))))return -EINVAL;
    if(fstat(fd,s)<0)return -errno;
    return S_ISREG(s->st_mode)&&s->st_size>=0?0:-EINVAL;
}
static int same_inode(const struct stat *a,const struct stat *b){
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino;
}
static int unchanged(const struct stat *a,const struct stat *b){
    return same_inode(a,b)&&a->st_size==b->st_size&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static off_t slot_offset(size_t slot){return (off_t)slot*RVL_SESSION_FRAME_BYTES;}
static int pts_valid(const uint64_t *p,size_t n){
    if(!p||n<1||n>RVL_SESSION_MAX_FRAMES)return 0;
    for(size_t i=0;i<n;i++)
        if((p[i]&UINT64_C(511))||p[i]>INT64_MAX||(i&&p[i]<=p[i-1]))return 0;
    return 1;
}
static int copy_frame(int from,int to,off_t a,off_t b,volatile const sig_atomic_t *cancelled){
    unsigned char buf[65536];
    for(off_t at=0;at<RVL_SESSION_FRAME_BYTES;){
        if(cancelled&&*cancelled)return -ECANCELED;
        const size_t ask=RVL_SESSION_FRAME_BYTES-at<(off_t)sizeof buf?
            (size_t)(RVL_SESSION_FRAME_BYTES-at):sizeof buf;
        const ssize_t n=pread(from,buf,ask,a+at);
        if(n<0&&errno==EINTR)continue;
        if(n<0)return -errno;
        if(!n)return -EIO;
        for(ssize_t wrote=0;wrote<n;){
            if(cancelled&&*cancelled)return -ECANCELED;
            const ssize_t k=pwrite(to,buf+wrote,(size_t)(n-wrote),b+at+wrote);
            if(k<0&&errno==EINTR)continue;
            if(k<0)return -errno;
            if(!k)return -EIO;
            wrote+=k;
        }
        at+=n;
    }
    return 0;
}
int rvl_session_cache_init(struct rvl_session_cache *s,int fd,size_t limit){
    if(!s||limit<1||limit>RVL_SESSION_MAX_FRAMES)return -EINVAL;
    struct stat z;
    const int rc=access_file(fd,&z,1,1);
    if(rc<0)return rc;
    if(z.st_size||z.st_nlink)return -EINVAL;
    *s=(struct rvl_session_cache){.fd=fd,.limit=limit};
    return 0;
}
int rvl_session_cache_lookup(const struct rvl_session_cache *s,uint64_t pts,size_t *idx){
    if(!legal_cache(s)||!idx||!pts_valid(&pts,1))return -EINVAL;
    for(size_t i=0;i<s->count;i++)if(s->pts[i]==pts){*idx=i;return 0;}
    return -ENOENT;
}
int rvl_session_cache_commit(struct rvl_session_cache *s,int fd,const uint64_t *pts,size_t n,
                             volatile const sig_atomic_t *cancelled){
    if(!legal_cache(s)||!pts_valid(pts,n))return -EINVAL;
    if(cancelled&&*cancelled)return -ECANCELED;
    struct stat to,from,after;
    int rc=access_file(s->fd,&to,1,1);
    if(rc<0)return rc;
    rc=access_file(fd,&from,1,0);
    if(rc<0)return rc;
    if(to.st_nlink||same_inode(&from,&to)||to.st_size<slot_offset(s->count))return -EINVAL;
    for(size_t i=0;i<n;i++){
        size_t ignored;
        rc=rvl_session_cache_lookup(s,pts[i],&ignored);
        if(rc!=-ENOENT)return rc?rc:-EEXIST;
    }
    if(n>s->limit-s->count)return -ENOSPC;
    if(from.st_size!=slot_offset(n))return -EMSGSIZE;
    for(size_t i=0;i<n;i++){
        rc=copy_frame(fd,s->fd,slot_offset(i),slot_offset(s->count+i),cancelled);
        if(rc<0)return rc;
    }
    rc=access_file(fd,&after,1,0);
    if(rc<0)return rc;
    if(!unchanged(&from,&after))return -ESTALE;
    if(cancelled&&*cancelled)return -ECANCELED;
    for(size_t i=0;i<n;i++)s->pts[s->count+i]=pts[i];
    s->count+=n;
    return 0;
}
int rvl_session_cache_emit(const struct rvl_session_cache *s,int fd,const uint64_t *pts,size_t n,
                           volatile const sig_atomic_t *cancelled){
    if(!legal_cache(s)||!pts_valid(pts,n))return -EINVAL;
    if(cancelled&&*cancelled)return -ECANCELED;
    struct stat from,to;
    int rc=access_file(s->fd,&from,1,0);
    if(rc<0)return rc;
    rc=access_file(fd,&to,0,1);
    if(rc<0)return rc;
    if(from.st_nlink||same_inode(&from,&to)||from.st_size<slot_offset(s->count))return -EINVAL;
    if(to.st_size)return -EEXIST;
    size_t slots[RVL_SESSION_MAX_FRAMES];
    for(size_t i=0;i<n;i++){
        rc=rvl_session_cache_lookup(s,pts[i],&slots[i]);
        if(rc<0)return rc;
    }
    for(size_t i=0;i<n;i++){
        rc=copy_frame(s->fd,fd,slot_offset(slots[i]),slot_offset(i),cancelled);
        if(rc<0)return rc;
    }
    if(cancelled&&*cancelled)return -ECANCELED;
    rc=access_file(fd,&to,0,1);
    return rc<0?rc:to.st_size==slot_offset(n)?0:-EIO;
}
