#ifndef RVL_NATIVE_GOP_COMMAND_H
#define RVL_NATIVE_GOP_COMMAND_H
#include <signal.h>
/* Batch requests must not decode a standard fallback. */
#define RVL_CFR24_BATCH_STRICT 2
/* Private integration: caller owns the immutable input pin and unpublished
 * private directory, and retains outer fsync and no-clobber publication. */
enum rvl_decode_route { RVL_ROUTE_STANDARD, RVL_ROUTE_CFR24, RVL_ROUTE_INELIGIBLE, RVL_ROUTE_RETRIED };
int rvl_pool_write(const char *,const char *,const char *,int,int,int,int,int,int,int,int,
                   volatile const sig_atomic_t *,enum rvl_decode_route *);
#endif
