#ifndef RVL_HOSTED_AVDECODE_H
#define RVL_HOSTED_AVDECODE_H
#include <stddef.h>
#include <stdint.h>
/* Private single-caller ABI. Except rvl_next (1 = frame, 0 = EOF), success is 0.
 * Failures are negative AVERROR values. Call rvl_close after a successful open,
 * including after errors; it returns the first sticky decoder/output error.
 * Plane references and dimensions are valid only after a successful next,
 * and only until the next next/close. Extent includes inter-row padding, not
 * padding after the last active row. Plane 0: Y, 1: U, 2: V. */
/* The only geometry above the 1920x1080 cap is exact 3840x2160,
 * enabled only for the exact validated CENTER or LEFT chroma mode. */
int rvl_open(void);
int rvl_next(void);
/* The immutable prefetch mode after open: 0 CENTER, 1 LEFT, negative on failure. */
int rvl_preview_chroma(void);
/* libavcodec FF_THREAD_* bitmask actually selected, 0 when single-threaded.
 * A negative return means the decoder is not open. No production option. */
int rvl_actual_thread_mode(void);
size_t rvl_width(void);
size_t rvl_height(void);
size_t rvl_stride(uint32_t plane);
size_t rvl_extent(uint32_t plane);
const uint8_t *rvl_plane(uint32_t plane);
/* Only descriptors 1 and 4 are accepted; the latter must be opened by the
 * trusted launcher before starting the process. The legacy functions use fd 1. */
int rvl_write_fd(uint32_t fd, const uint8_t *bytes, size_t length);
int rvl_write_rows_fd(uint32_t fd, const uint8_t *src, size_t stride, size_t col_bytes, size_t rows);
int rvl_write(const uint8_t *bytes, size_t length);
int rvl_write_rows(const uint8_t *src, size_t stride, size_t col_bytes, size_t rows);
int rvl_close(void);
#endif
