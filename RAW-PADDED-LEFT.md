# Keep LEFT chroma siting in a padded 4K NV12 pyramid

Use this mode to convert caller-declared LEFT-sited 8-bit 3840×2160 planar
I420 to 1920×1080 and 960×540 NV12 in one job. Both results retain the
declared LEFT siting; no CENTER conversion or gamma remapping takes place.
The pinned x86-64 FFmpeg 9.1 AREA reference uses different first-column
weights and final-row rounding from the CENTER path. The two rounds are
performed separately and checked byte by byte.

**Requirements:** Linux x86-64-v3 (AVX2), glibc 2.34+, trusted local
paths, and 1–240 complete frames with 4096/2048/2048-byte Y/U/V strides.
No metadata is present in a raw I420 stream or NV12 output: the caller must
verify and record siting out of band. The tool does not detect or relabel
chroma, transform a color matrix, alter range, preserve codec timing, or
accept compressed input here. LEFT is not available for packed input or
in combination with a gamma curve.

From the extracted Linux archive, generate the two verified files:

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-left-padded.i420 \
  --output-dir output-left --padded-i420 --chroma-left --json
(cd output-left && sha256sum -c ../sample/left-expected.sha256)
```

The tool reports `chroma_location: "left"` for this mode and atomically
publishes both outputs together without replacing an existing destination.
Use `--chroma-center` instead, not in addition, for actual CENTER input.

The native worker is compiled with pinned official Rattle O3 but is not
formally proved; the standalone executable does not require FFmpeg at
runtime. This scope is not H.264 decode, encoding, an FFmpeg replacement,
a general resizer, or macOS/Windows support.
