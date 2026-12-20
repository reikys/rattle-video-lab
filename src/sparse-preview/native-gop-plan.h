#ifndef RVL_NATIVE_GOP_PLAN_H
#define RVL_NATIVE_GOP_PLAN_H
#include <stddef.h>
#include <stdint.h>
enum { RVL_PLAN_TARGETS=32, RVL_PLAN_ANCHORS=4096 };
struct rvl_plan_anchor { int64_t pts,dts,pos; uint32_t size, ordinal; };
struct rvl_plan_job { size_t anchor_index; uint64_t weight; size_t count; uint8_t slots[RVL_PLAN_TARGETS]; };
struct rvl_plan { size_t count; struct rvl_plan_job jobs[RVL_PLAN_TARGETS]; };
/* Scheduling only; never substitutes for actual MOV/IDR or selected-frame validation. */
int rvl_plan_make(struct rvl_plan *, const int64_t *, size_t, const struct rvl_plan_anchor *, size_t, uint64_t, uint64_t);
int rvl_plan_offsets(const struct rvl_plan *, size_t, uint64_t, uint64_t[RVL_PLAN_TARGETS]);
#endif
