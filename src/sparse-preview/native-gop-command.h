#ifndef RVL_NATIVE_GOP_COMMAND_H
#define RVL_NATIVE_GOP_COMMAND_H
#include <signal.h>
/* Private integration: caller owns the immutable input pin and unpublished
 * private directory, and retains outer fsync and no-clobber publication. */
int rvl_pool_write(const char *,const char *,const char *,int,int,int,int,int,int,int,
                   volatile const sig_atomic_t *);
#endif
