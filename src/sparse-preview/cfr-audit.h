#ifndef RVL_PRIVATE_CFR_AUDIT_H
#define RVL_PRIVATE_CFR_AUDIT_H
#include <stddef.h>
#include <stdint.h>

#define RVL_CFR_MAX_PICTURES 4096u
struct rvl_cfr_audit {
    uint64_t seen[RVL_CFR_MAX_PICTURES/64u];
    unsigned n;
    int64_t last_dts;
    int failed;
};
/* Strict positive subset, still not a proof of decoder frame identity. */
int rvl_cfr_note(struct rvl_cfr_audit *,const uint8_t *,size_t,unsigned,unsigned,int64_t,int64_t);
int rvl_cfr_completed(const struct rvl_cfr_audit *,unsigned);
#endif
