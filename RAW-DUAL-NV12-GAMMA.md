# Dual-resolution raw NV12 with optional luma gamma 0.8

Convert one packed 3840×2160 CENTER-sited 8-bit I420 file into 1920×1080
and cascaded 960×540 packed NV12. Add `--luma-gamma-08` to apply
`floor(255 × (Y/255)^0.8 + 0.5)` independently to each already-resized luma
plane. The 540p downscale uses unadjusted 1080p values and rounds twice.
The curve operates on numeric codes. This is not transfer-function, range or
color management; it does not change U/V values beyond normal downscaling.
Without the flag the output is unchanged from alpha.16.

**Linux x86-64-v3 (AVX2) only**, glibc 2.34 or newer, Linux openat2 and
close_range (normally Linux 5.9+), mounted /proc, and trusted immutable
input/installation and a local filesystem with directory fsync and
no-replace renames. Keep both workers next to the launcher. No FFmpeg,
Rattle compiler or Git required to run. No compressed video, audio, PTS,
Mac, Windows or GPU support claimed.

```sh
sha256sum -c SHA256SUMS
./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420 \
  --output-dir gamma-preview --chroma-center --luma-gamma-08 --json
(cd gamma-preview && sha256sum -c ../sample/gamma08-expected.sha256)
```

One frame creates `half-1920x1080.nv12` and `quarter-960x540.nv12`
under the new output directory. JSON success includes `luma_curve: "gamma08"`
when enabled. Existing destinations are not overwritten. On a directory
sync error after rename, JSON may report `output_committed:true`; inspect
the existing files rather than retrying into the same path. Exit 7 means the
result report was not delivered. Forced termination may leave private staging.

The specialized raw workers are native Rattle O3 builds, unproved. The gamma
operation is not an H.264 or general transcoding performance comparison.
