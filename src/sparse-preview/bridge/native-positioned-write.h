#ifndef RVL_NATIVE_POSITIONED_WRITE_H
#define RVL_NATIVE_POSITIONED_WRITE_H
#include <stddef.h>
#include <stdint.h>
/* Private launcher staging only. Caller must reserve an exclusive slot. */
int rvl_pwrite_exact_at(int fd,const void *,size_t,uint64_t);
#endif
