#ifndef RVL_NATIVE_GOP_EXEC_H
#define RVL_NATIVE_GOP_EXEC_H
#include "native-gop-env.h"
struct rvl_gop_launch {
    const char *core_path;  /* caller-pinned sibling executable */
    const struct rvl_gop_env *values;
    int input,high,low,trace; /* caller-owned stable FDs >= 10, CLOEXEC */
    int dual,left;           /* only supported profiles chosen by caller */
    int control;             /* private typed decline pipe when CFR is enabled */
    int cfr_skip;            /* trusted scanner hint from internal protocol */
    unsigned threads;       /* private worker budget, not user env */
};
/* This runs only inside a worker child. Success replaces the process. */
int rvl_gop_exec(const struct rvl_gop_launch *);
#endif
