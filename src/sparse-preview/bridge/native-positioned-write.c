#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include "native-positioned-write.h"
#include <errno.h>
#include <limits.h>
#include <unistd.h>
_Static_assert(sizeof(off_t)>=8,"native indexed output requires 64-bit offsets");
int rvl_pwrite_exact_at(int fd,const void *buf,size_t n,uint64_t base)
{
    if(fd<0 || (!buf&&n) || base>INT64_MAX || (uint64_t)n>INT64_MAX-base || n>SSIZE_MAX)
        return -EINVAL;
    const unsigned char *p=buf;
    size_t wrote=0;
    while(wrote<n){
        ssize_t r=pwrite(fd,p+wrote,n-wrote,(off_t)(base+wrote));
        if(r<0 && errno==EINTR)continue;
        if(r<0)return -errno;
        if(r==0)return -EIO;
        wrote+=(size_t)r;
    }
    return 0;
}
