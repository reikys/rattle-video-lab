#include "native-gop-index.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    struct rvl_verified_index x;
    const char *const old="1/12288\n0:-512:155:1024\n";
    const char *const allowed="1/12288\n0:-512:155:1024\nstatic-config=1\n";
    assert(!rvl_read_index(old,strlen(old),&x)&&!x.static_config&&x.count==1);
    assert(!rvl_read_index(allowed,strlen(allowed),&x)&&x.static_config==1&&x.count==1);
    const char *const bad[]={"1/12288\nstatic-config=1\n",
        "1/12288\n0:-512:155:1024\nstatic-config=1\n0:-512:155:1024\n",
        "1/12288\n0:-512:155:1024\nstatic-config=0\n",
        "1/12288\n0:-512:155:1024\nstatic-config=1",
        "1/12288\n0:-512:155:1024\nstatic-config=1\nstatic-config=1\n"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);i++)
        assert(rvl_read_index(bad[i],strlen(bad[i]),&x)<0);
    puts("Index guard supports the absent legacy flag, one exact trailing flag, and rejects extra/invalid flags");
}
