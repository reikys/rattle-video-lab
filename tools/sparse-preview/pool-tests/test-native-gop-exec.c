#include "native-gop-exec.h"
#include <assert.h>
#include <errno.h>
#include <stdio.h>
int main(void)
{
    struct rvl_gop_env e={.ticks="1",.anchors="0:0:64:32",.output_slots="0",.time_base="1/12288"};
    struct rvl_gop_launch o={.core_path="/no/execution",.values=&e,.input=10000,.high=10001,.low=10002,.trace=10003,.dual=1,.left=1,.threads=2};
    assert(rvl_gop_exec(NULL)==-EINVAL);
    assert(rvl_gop_exec(&o)==-EBADF);
    o.threads=0;assert(rvl_gop_exec(&o)==-EINVAL);
    o.threads=1;o.core_path="relative";assert(rvl_gop_exec(&o)==-EINVAL);
    puts("private worker environment: invalid descriptors, thread cap and relative executable rejected");
    return 0;
}
