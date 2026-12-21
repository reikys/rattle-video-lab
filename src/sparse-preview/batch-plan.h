#ifndef RVL_BATCH_PLAN_H
#define RVL_BATCH_PLAN_H
#include <stddef.h>
#include <stdint.h>
enum { RVL_BATCH_MAX_JOBS=8, RVL_BATCH_MAX_TIMES=32, RVL_BATCH_MAX_MANIFEST=8192, RVL_BATCH_NAME_MAX=32, RVL_BATCH_TIMES_TEXT=768 };
struct rvl_batch_time { uint32_t num,den; };
struct rvl_batch_job { char name[RVL_BATCH_NAME_MAX+1]; uint8_t count, slot[RVL_BATCH_MAX_TIMES]; };
struct rvl_batch_plan {
 unsigned count, unique_count;
 struct rvl_batch_job job[RVL_BATCH_MAX_JOBS];
 struct rvl_batch_time unique[RVL_BATCH_MAX_TIMES];
};
/* Writes no result on invalid input. errno-style negative result. */
int rvl_batch_parse(const unsigned char *,size_t,struct rvl_batch_plan *);
int rvl_batch_times(const struct rvl_batch_plan *,char *,size_t);
#endif
