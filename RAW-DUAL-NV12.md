# Rattle dual-resolution raw NV12 previews

Read one packed 3840×2160 **CENTER-sited, 8-bit I420** file and write exact
1920×1080 and cascaded 960×540 **NV12** files. The 540p operation rounds each
2×2 stage separately, not a direct 4×4 average. No color/range conversion,
compressed media, audio or timestamp metadata. No FFmpeg, Git, Python, or
Rattle compiler required to run the package.

**Linux x86-64-v3 (AVX2) only.** Requires glibc 2.34 or newer, Linux openat2
and close_range (normally Linux 5.9+), /proc, and a trusted destination
filesystem supporting directory fsync and no-replace renames. Keep both
executables together. Paths must not traverse symlinks; input and
installation must remain unchanged. macOS and Windows are not verified.

## Quick start

```sh
sha256sum -c SHA256SUMS
./bin/rattle-pyramid-nv12 --version
./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420 \
  --output-dir preview --chroma-center --json
(cd preview && sha256sum -c ../sample/expected.sha256)
```

A successful run reports one frame and creates both output files together
under the new directory. Existing paths are not overwritten. Raw input does
not contain a chroma tag; declare CENTER only when it is known.

If directory sync fails after the rename, an I/O error can report
`output_committed:true`; inspect the existing outputs before retrying.
Exit 7 means the result report could not be delivered. Catchable cancellation
before publication removes staging; forced termination may leave staging.

The native Rattle O3 worker is specialized and unproved. This is a standalone
raw-frame addition; the alpha.15 indexed H.264 preview remains separate.
