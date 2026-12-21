#ifndef RVL_PRIVATE_AVCC_PROGRESSIVE
#define RVL_PRIVATE_AVCC_PROGRESSIVE
#include <stddef.h>
#include <stdint.h>
/* Positive evidence only: a supported sole avcC SPS declares frame_mbs_only_flag=1. */
int rvl_avcc_progressive_single_sps(const uint8_t *data,size_t len,unsigned *pps_id);
int rvl_single_slice_binding(const uint8_t *payload,size_t len,unsigned pps_id);
#endif
