// Private fixed-layout prototype. Reuses the native Rattle planar kernel ABI.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <unistd.h>
enum { WIDTH=3840, HEIGHT=2160, YSTRIDE=4096, CSTRIDE=2048,
       YSIZE=YSTRIDE*HEIGHT, CSIZE=CSTRIDE*(HEIGHT/2), FRAME=YSIZE+2*CSIZE };
static uint8_t *buffer;
static int fd=-1, left, frames;
static off_t offset;
static uint8_t *map_address;
static size_t map_bytes;
static size_t written[2];
static int first_frame;
static bool positioned;
static struct stat initial;
static int small_integer(const char *key,int *v){
    const char *p=getenv(key);
    if(!p||!*p||(*p=='0'&&p[1]))return -1;
    unsigned x=0;
    for(;*p;p++){
      if(*p<'0'||*p>'9')return -1;
      x=10*x+(unsigned)(*p-'0');
      if(x>240)return -1;
    }
    *v=(int)x;return 0;
}
int rvl_h264_open(void) {
    fd=fcntl(3,F_DUPFD_CLOEXEC,10);
    if(fd<0 || fstat(fd,&initial)<0 || !S_ISREG(initial.st_mode) ||
       initial.st_size<FRAME || initial.st_size%FRAME || initial.st_size>240LL*FRAME)return -1;
    int all=(int)(initial.st_size/FRAME);
    frames=all;
    if(getenv("RVL_RAW_FIRST")||getenv("RVL_RAW_COUNT")){
        if(small_integer("RVL_RAW_FIRST",&first_frame)<0||small_integer("RVL_RAW_COUNT",&frames)<0||
           frames<1||first_frame>=all||frames>all-first_frame)return -1;
        positioned=true;
        struct stat hi,lo;
        if(fstat(1,&hi)<0||fstat(4,&lo)<0||!S_ISREG(hi.st_mode)||!S_ISREG(lo.st_mode)||
           (hi.st_ino==lo.st_ino&&hi.st_dev==lo.st_dev) ||
           (hi.st_dev==initial.st_dev&&hi.st_ino==initial.st_ino)||
           (lo.st_dev==initial.st_dev&&lo.st_ino==initial.st_ino))return -1;
        int a=fcntl(1,F_GETFL),b=fcntl(4,F_GETFL);
        if(a<0||b<0||(a&(O_APPEND|O_PATH))||(b&(O_APPEND|O_PATH))||
           (a&O_ACCMODE)==O_RDONLY||(b&O_ACCMODE)==O_RDONLY)return -1;
        offset=(off_t)first_frame*FRAME;
    }
    left=frames;
    const long granule=sysconf(_SC_PAGESIZE);
    if(granule<1 || offset%(off_t)granule)return -1;
    map_bytes=(size_t)frames*FRAME;
    void *p=mmap(NULL,map_bytes,PROT_READ,MAP_PRIVATE,fd,offset);
    if(p==MAP_FAILED)return -1;
    if(p==NULL){munmap(p,map_bytes);return -1;}
    map_address=(uint8_t *)p;
    return 0;
}
void rvl_h264_close(void) {
    if(fd>=0)close(fd);
    if(map_address)munmap(map_address,map_bytes);
}
static bool unchanged(void) {
    struct stat after;
    return fstat(fd,&after)==0 && after.st_dev==initial.st_dev && after.st_ino==initial.st_ino &&
      after.st_size==initial.st_size && after.st_mtim.tv_sec==initial.st_mtim.tv_sec &&
      after.st_mtim.tv_nsec==initial.st_mtim.tv_nsec && after.st_ctim.tv_sec==initial.st_ctim.tv_sec &&
      after.st_ctim.tv_nsec==initial.st_ctim.tv_nsec;
}
int rvl_h264_next(void) {
    if(!left)
        return unchanged() && written[0]==(size_t)frames*3110400 &&
               written[1]==(size_t)frames*777600?0:-1;
    buffer=map_address+(size_t)(frames-left)*FRAME;
    left--;
    return 1;
}
const uint8_t *rvl_h264_plane(uint32_t i) {
    if(i==0)return buffer;
    if(i<3)return buffer+YSIZE+(i-1)*CSIZE;
    return NULL;
}
size_t rvl_h264_stride(uint32_t i){return i==0?YSTRIDE:i<3?CSTRIDE:0;}
int rvl_h264_write(uint32_t target,const uint8_t *p,size_t size){
    if(target!=1 && target!=4)return -1;
    const unsigned i=target==4;
    const size_t limit=(size_t)frames*(i?777600:3110400);
    if(written[i]>limit || size>limit-written[i])return -1;
    while(size){
        ssize_t n=positioned?pwrite((int)target,p,size,(off_t)((size_t)first_frame*(i?777600:3110400)+written[i])):
          write((int)target,p,size);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return -1;
        p+=n;size-=(size_t)n;written[i]+=(size_t)n;
    }
    return 0;
}
