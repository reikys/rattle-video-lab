#include "native-gop-index.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void)
{
    const char *ok="1/12288\n0:-1024:6999:340\n24576:23552:11180053:1345641\n";
    struct rvl_verified_index q;
    assert(!rvl_read_index(ok,strlen(ok),&q));
    assert(q.count==2&&q.denominator==12288&&q.anchors[0].dts==-1024);
    assert(q.anchors[1].size==1345641&&q.anchors[1].ordinal==1);
    const char *bad[]={"1/0\n0:-1:64:10\n","1/12288\n1:-1:64:10\n",
        "1/12288\n0:-1:64:10","1/12288\n0:-9223372036854775808:64:10\n",
        "1/12288\n0:-1:64:10\n10:8:67:10\n","1/12288\n0:-1:64:10\n10:11:90:10\n",
        "1/12288\n0:-1:64:16777217\n","1/12288\n0:-1:64:10\n\n"};
    for(size_t i=0;i<sizeof(bad)/sizeof(bad[0]);i++)assert(rvl_read_index(bad[i],strlen(bad[i]),&q)<0);
    assert(rvl_read_index(ok,RVL_INDEX_MAX_BYTES+1,&q)<0);
    puts("strict own scanner pipe parsing, bounds and chronology passed");
    return 0;
}
