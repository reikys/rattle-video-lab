#ifndef RVL_SESSION_CACHE_H
#define RVL_SESSION_CACHE_H
#include <stdint.h>
#include <stddef.h>
#include <signal.h>
enum { RVL_SESSION_FRAME_BYTES = 3110400, RVL_SESSION_MAX_FRAMES = 32 };
struct rvl_session_cache {
    uint64_t pts[RVL_SESSION_MAX_FRAMES];
    size_t count, limit;
    int fd;
};
/* Caller owns private descriptors and source-version checks.
 * Cache must be an empty anonymous regular O_RDWR file. PTS are 1/12288.
 * No cache index mutation until all new frame bytes are written. */
int rvl_session_cache_init(struct rvl_session_cache *,int,size_t);
int rvl_session_cache_lookup(const struct rvl_session_cache *,uint64_t,size_t *);
int rvl_session_cache_commit(struct rvl_session_cache *,int,const uint64_t *,size_t,volatile const sig_atomic_t *);
int rvl_session_cache_emit(const struct rvl_session_cache *,int,const uint64_t *,size_t,volatile const sig_atomic_t *);
#endif
