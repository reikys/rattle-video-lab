# Rattle Video Lab

**Alpha.5: 31.4× alpha.1’s speed on the same raw I420→NV12 job.**

Raw video tools for AI agents. The native Rattle CLI converts I420 to NV12,
applies a luma LUT, resizes 4K CENTER or LEFT I420 to 1080p, and can produce
full-size NV12 plus half-size CENTER I420 in one read. It does not call FFmpeg.

**Linux x86-64-v3 (AVX2).** Official Rattle toolchain, O3, without application
proof checking. No compressed media, macOS, or Windows support.

[Download alpha.5](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.5) · [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

## Release speed: the same raw NV12 job

On the same 24 raw 960×540 frames, alpha.5 was **31.4×** as fast as alpha.1
and **3.42×** as fast as FFmpeg 9.1. Median wall time across separate runs
was 295.8 ms for alpha.1, 38.8 ms for FFmpeg and 9.3 ms for alpha.5. All six
binaries produced byte-identical output in 12 matched blocks on one logical CPU.

![Raw NV12 release comparison: alpha.1 295.8 ms, alpha.2 300.4 ms, alpha.3 9.7 ms, alpha.4 9.0 ms, alpha.5 9.3 ms and FFmpeg 9.1 38.8 ms.](assets/release-nv12-comparison.svg)

The main speed jump came with native O3 in alpha.3. Alpha.4 and alpha.5
extended what the tool can process; the same NV12 test did not show a
further clear speed gain. [Full intervals, raw runs and replay](BENCHMARK-RELEASE-NV12.md).
These figures are for raw layout conversion, not 4K resize or H.264.

## Quick start

From the unpacked alpha.5 Linux archive, keep the CLI and engine executables
together in `bin/`. The samples run without Git, a Rattle compiler, or FFmpeg
installed. Use a trusted writable working directory, glibc 2.34 or later (tested on
2.41), and a mounted `/proc`. Use new output paths. Atomic file output
requires a writable filesystem supporting `O_TMPFILE` and `linkat`; fan-out
requires `renameat2(RENAME_NOREPLACE)`. Raw stdout is streaming and not
atomic: discard streamed bytes if the command fails.

**Ask your agent:** “Run the raw-video examples. Check exit status and frame
counts, verify the checksums, and compare the two CENTER 1080p I420 outputs.”

```sh
./bin/rattle-video-lab --input sample/sample-i420.yuv --output sample-output.nv12 --width 8 --height 4 --json
./bin/rattle-video-lab --input sample/sample-i420.yuv --output gamma-output.nv12 --width 8 --height 4 --luma-lut sample/gamma08.lut --range-full --json
./bin/rattle-video-lab --input sample/sample-4k-i420.yuv --output half.i420 --width 3840 --height 2160 --box2-center --json
./bin/rattle-fanout --input sample/sample-4k-i420.yuv --output-dir fanout --chroma-center --json
sha256sum -c sample/expected-output.sha256
cmp half.i420 fanout/half-1920x1080.i420
./bin/rattle-video-lab --input sample/sample-left-4k.i420 --output left-output.i420 --width 3840 --height 2160 --box2-left --json
sha256sum -c sample/left-output.sha256
```

The NV12 and LUT commands report 3 frames; CENTER and fan-out report 2.
The LEFT sample reports 1 frame and `chroma_location: "left"`.
The standalone resize and fan-out half-size output match byte for byte. The checksums passed on the public alpha.5 package. The Luma LUT changes only full-range luma code values; it is not
a color-managed transfer. Check the process exit code before trusting JSON.
If report delivery fails (exit 7), verify the destination before retrying.

**What it returns**

Observed JSON from the bundled gamma example. The elapsed time is from this
one sample run, not a benchmark.

```json
{"schema_version":1,"status":"ok","output":"gamma-output.nv12","frames":3,"elapsed_ms":3.166,"error":null}
```

![First frame from the verified bundled 8×4 synthetic sample: gray luma tiles before and after the gamma LUT. The highlighted code value changes from 53 to 73.](assets/gamma-sample.svg)

## Benchmarks

### Fixed 4K LEFT I420 → 1080p I420

In the **published alpha.5 package**, 4K LEFT downscaling was **2.17×**
as fast as pinned FFmpeg 9.1 on one logical CPU (95% interval 1.62–2.69)
and **1.34×** with a four-logical-CPU budget (1.10–1.57), with 24 paired
trials per budget and byte-identical output on the independent La Jolla Cove fixture.

![Actual alpha.5 package measurements for raw LEFT resizing, 2.17× on one logical CPU and 1.34× using a four-CPU budget.](assets/raw-left-packaged.svg)

`--box2-left` takes tightly packed 3840×2160 8-bit I420 with limited-range
BT.709 and explicitly declared LEFT chroma. It writes 1920×1080 packed LEFT
I420 using the tested FFmpeg 9.1 x86 AVX2 SWS_AREA rounding. Raw input has no
chroma metadata; the flag does not detect siting or convert color space.
[Pixel comparison, methods and run data](BENCHMARK-RAW-LEFT.md).

### Resize packed 4K CENTER I420 to 1080p

Alpha.5 retains standalone CENTER resizing and one-read fan-out. The prior
**published alpha.4** package clocked **2.11×** versus pinned FFmpeg 9.1
on an independent raw CENTER fixture (95% interval 1.04–2.54, 24 paired
trials, one logical CPU, byte-identical output). This is an alpha.4 result,
not an alpha.5 measurement. Use `--box2-center` on already CENTER-sited
3840×2160 8-bit packed I420. [Protocol, data and footage credit](BENCHMARK-RAW-CENTER.md).

### Earlier release benchmarks

- [Alpha.3 raw I420→NV12, no LUT](BENCHMARK-PLAIN-NV12.md): two separate fixtures and comparable FFmpeg 9.1 runs.
- [Earlier gamma LUT + NV12 study](BENCHMARKS.md): distinct inputs, methods and raw results.
- [Release notes and feature history](RELEASE-NOTES.md).

## Limits

This bundle does not accept compressed media or containers and does not
process audio or timestamps. There is no native macOS or Windows build.
The separate H.264 full-pipeline performance target remains unmet. Do not
read the raw timings as an H.264 or general FFmpeg replacement claim.
