# Padded I420 input for dual-resolution NV12

The padded mode reads one 3840×2160, 8-bit, CENTER-sited I420 frame after
another, with explicit Y/U/V row strides of 4096/2048/2048 bytes. Each
file contains 1–240 complete frames. Padding bytes are ignored; they are
not pixels. There is no file header. Do not use this mode for packed input
or files with different strides, interlacing or chroma placement.

The CLI writes packed 1920×1080 and cascaded 960×540 NV12. Padded mode defaults to no luma remapping. Add
--luma-gamma-08 to apply the fixed numeric gamma curve. The second scale
uses the unadjusted first-scale luma and rounds separately. This is not
transfer-function conversion. The original packed modes are unchanged.

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-center-padded.i420 \
  --output-dir padded-preview --chroma-center --padded-i420 --json
(cd padded-preview && sha256sum --strict -c ../sample/expected.sha256)
```

On success, JSON reports the padded input layout, completed frame count,
worker count and observed runtime. Up to four workers write disjoint
frame ranges in order, without a second pass to compact source rows or
combine temporary outputs. The final output directory must not exist.
The two files are published together after workers exit, sizes match,
and files are synchronized. A directory-sync failure after rename can
still report that output was committed: verify the output before retrying.
Exit 7 means the result report failed to reach the caller.

Linux x86-64-v3 (AVX2) only, with mounted /proc and support for openat2,
close_range, directory fsync and atomic no-replace rename on a trusted local
filesystem. Keep the installation and source immutable. Do not substitute
a padded worker for a packed worker. There is no blocked-file-I/O watchdog,
and a forced kill can leave a private staging directory for manual cleanup.
No compressed input, audio, timestamps, GPU, macOS or Windows support claimed.
The specialized Rattle O3 kernel is unproved. FFmpeg is not required to run it.

Padded input is mapped read-only by frame range. Never modify or truncate
the input during processing. File-backed pages can count toward per-process
RSS. The launcher and padded worker require system glibc 2.34 or newer.
