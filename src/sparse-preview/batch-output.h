#ifndef RVL_BATCH_OUTPUT_H
#define RVL_BATCH_OUTPUT_H
#include "batch-plan.h"
#include <signal.h>
/* Caller owns a newly created 0700, empty stage directory. Never commits it.
 * On failure caller removes the temporary stage; this routine creates only
 * validated job names + fixed output/PTS files inside that directory. */
int rvl_batch_scatter(int stage_fd,int input_fd,const struct rvl_batch_plan *,const uint64_t *,
                      size_t bytes_per_frame,const volatile sig_atomic_t *cancelled);
#endif
