#ifndef RVL_NATIVE_GOP_SUPERVISOR_H
#define RVL_NATIVE_GOP_SUPERVISOR_H
#include <signal.h>
#include <stddef.h>
#define RVL_JOB_CFR_DECLINE 80 /* internal typed result only */
#include <stdint.h>
/* Single-threaded parent only. Child callback sets and validates its own
 * FDs/process environment; completion is verified separately by the parent. */
typedef int (*rvl_single_job)(size_t job,void *context);
int64_t rvl_gop_deadline(void);
int rvl_run_bounded_jobs_until(size_t,unsigned,rvl_single_job,void *,
                               volatile const sig_atomic_t *,int64_t);
int rvl_run_bounded_jobs(size_t count,unsigned width,rvl_single_job,void *,
                         volatile const sig_atomic_t *cancelled);
#endif
