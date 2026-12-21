# Rattle Video Lab

## One 1080p NV12 file, 1.61× vs optimized FFmpeg 9.1 on a warm input

Use the new `--half-only` option to convert padded 4K LEFT I420 to one 1080p NV12 file without writing a 540p companion. The two-resolution mode is unchanged.

The packaged native Rattle O3 binary took **83.4 ms** vs **135.6 ms** for a tuned direct FFmpeg 9.1 libswscale path: **1.61×** paired median [1.56, 1.91] with warm input pages. The test used 24 balanced pairs on four AMD EPYC 7763 logical CPUs. All timed 1080p outputs matched byte for byte. The timed work ran from file input through durable file output.

![Median whole-file latency for the same padded LEFT 1080p output, warm and cold](assets/alpha21-padded-left-1080.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.21) · [Quick start and agent CLI](RAW-PADDED-LEFT-1080.md) · [Benchmarks and raw data](BENCHMARK-PADDED-LEFT-1080.md) · [한국어](RAW-PADDED-LEFT-1080.ko.md)

Cold input is a separate condition; these results are **not** a general cold-storage, H.264, macOS, Windows, or optimized C speed claim.

## Padded LEFT 4K to dual NV12: 1.54–2.06× vs FFmpeg 9.1

Alpha.20 converts explicitly LEFT-sited padded I420 to 1080p and 540p
NV12 without moving chroma to CENTER or applying gamma. The paired result
uses the strongest tested FFmpeg 9.1 implementation on the same four
logical CPUs; **51,840 timed output frames matched byte for byte**.
On the unused Lucy launch-preparation footage, the paired speed was **1.55× [1.49, 1.80]**.
This is Linux AVX2 raw preprocessing, not compressed decode or encoding.

![LEFT raw file-to-file speed with paired 95% intervals](assets/alpha20-padded-left-vs-ffmpeg.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.20) · [Quick start](RAW-PADDED-LEFT.md) · [Benchmarks and raw data](BENCHMARK-PADDED-ALPHA20.md) · [한국어](RAW-PADDED-LEFT.ko.md)

## Padded 4K to dual NV12 without luma remapping: 1.39–1.51× vs equally parallel libswscale

Linux alpha.19 supports padding without requiring gamma. Read 4K CENTER
I420 rows at 4096/2048/2048 bytes and write 1080p and 540p NV12. Against
the strongest tested FFmpeg 9.1 libswscale path with the same four
partitions, all 59,520 timed output frames matched. This is raw
preprocessing, not H.264 transcoding. Optional gamma remains available.

![No-gamma padded raw preview speed versus the strongest reference, with 95% intervals.](assets/alpha19-padded-plain-vs-ffmpeg.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.19) · [Quick start](RAW-PADDED-PLAIN.md) · [Benchmarks and raw data](BENCHMARK-PADDED-ALPHA19.md) · [한국어](RAW-PADDED-PLAIN.ko.md)

## Padded 4K I420 to dual NV12: 1.34–1.42× vs equally parallel FFmpeg 9.1 libswscale

The Linux alpha.18 release accepts explicit 4096/2048/2048-byte Y/U/V row
strides and writes 1080p and 540p NV12 with fixed gamma-0.8 luma. Across
five real-derived clips, including a separately measured new scene, all
80,640 timed output frames were byte-identical. This is padded raw
preprocessing, not H.264 transcoding.

![Paired file-to-file speed versus the fastest tested reference, with 95% intervals.](assets/alpha18-padded-vs-ffmpeg.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.18) · [Quick start](RAW-PADDED.md) · [Benchmarks and data](BENCHMARK-PADDED-ALPHA18.md) · [한국어](RAW-PADDED.ko.md)

## 4K gamma + dual NV12 previews: 1.44–1.46× vs tuned FFmpeg 9.1

Read one **4K packed CENTER I420** file and write **1080p and 540p NV12**
with a fixed gamma-0.8 luma curve. Native Rattle O3 produced the same bytes
in all 5,760 timed output frames across three real-derived inputs,
including a separate Rhine aerial holdout. Both workers run on Linux x86-64
AVX2. Results are specifically for optional gamma mode, not H.264 or the
default no-gamma path.

![Alpha.17 vs FFmpeg 9.1, 1.44–1.46 times the paired median speed with 95% intervals.](assets/alpha17-gamma-vs-ffmpeg.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.17) · [Quick start](RAW-DUAL-NV12-GAMMA.md) · [Benchmarks and data](BENCHMARK-RAW-GAMMA-ALPHA17.md) · [한국어](README.ko.md)

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-center.i420   --output-dir gamma-preview --chroma-center --luma-gamma-08 --json
(cd gamma-preview && sha256sum -c ../sample/gamma08-expected.sha256)
```

![Two views of the same Cloud frame, default output on the left and gamma 0.8 output on the right.](assets/alpha17-cloud-sample.webp)

*Actual 1080p output, downsized for display. Left: default; right: gamma 0.8. Adapted from [Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm), John Fowler, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).*

## 4K raw to two NV12 previews: 1.28–1.32× on 2160p Demo

Read one 4K CENTER-sited I420 file and write exact **1080p and 540p NV12**
together. Native Rattle O3 was **1.28–1.32× the speed of tuned FFmpeg 9.1**
on two runs of the 2160p Demo fixture (95% lower bounds 1.23 and 1.24,
respectively). Pixel bytes matched on both fixtures. The Cloud fixture did
not reproduce a clear wall-time win and had slower p95 in both runs. Raw
preprocessing only; Linux x86-64 AVX2. This is not H.264 transcoding.

![FFmpeg comparison across initial and repeat runs. 2160p Demo repeats the speed advantage; Cloud does not.](assets/alpha16-raw-nv12-vs-ffmpeg.svg)

[Download for Linux](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.16) · [Quick start](RAW-DUAL-NV12.md) · [Benchmarks and raw evidence](BENCHMARK-RAW-DUAL-NV12-ALPHA16.md) · [한국어](README.ko.md)

For timestamped previews from compressed H.264, use alpha.15 below.

## Concurrent 4K previews on the alpha.15 release

**1.23× the speed of grouped FFmpeg 9.1** (paired 95% interval **1.20–1.26×**). The actual Linux download took **6.62 s vs 8.22 s** for two simultaneous 4K-to-1080p preview sessions with equal frame reuse on four logical CPUs. Both tools wrote identical pixels and source timestamps.

![Actual alpha.15 took 6.62 seconds against 8.22 seconds for grouped FFmpeg, a paired 1.23×.](assets/alpha15-public-vs-grouped.svg)

[Linux alpha.15](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [Archive quick start](SESSION-PREVIEW.md) · [Measured release, raw data, and scope](BENCHMARK-PUBLIC-GROUPED-ALPHA15.md) · [한국어](README.ko.md)

The **1.97×** result used one FFmpeg launch per missing timestamp; grouping those seeks was faster, so **1.23×** is the more useful comparison. Neither is a general transcoding result.

## Separate alpha.15 candidate-build result

**1.38× the speed of optimized FFmpeg 9.1** with the same frame reuse (paired 95% interval **1.30–1.47×**). Two concurrent preview clients sharing four logical CPUs: **11.69 s vs 16.55 s**, with 51% less paired CPU time; exact 1080p pixels and source PTS. This is not a general transcoder.

![Concurrent alpha.15 against equal-cache FFmpeg](assets/alpha15-session-vs-ffmpeg.svg)

[Linux alpha.15](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [Archive quick start](SESSION-PREVIEW.md) · [Current benchmark and limitations](BENCHMARK-SESSION-ALPHA15.md) · [한국어](README.ko.md)

## Alpha.15: faster keyframe-adjacent seeks

With the same exact frame requests just before a confirmed keyframe, strict batch/session mode now starts at that keyframe instead of replaying the preceding GOP. The tested session requests were **11.92× and 4.52× faster than alpha.14** on two real 4K clips with byte-identical output. Non-IDR planning bounds and legacy routing are unchanged. This is a version comparison for a specific seek pattern, not an FFmpeg speedup claim.

[Linux alpha.15](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [Keyframe evidence and limits](BENCHMARK-IDR-ALPHA15.md) · [한국어](README.ko.md)

![Alpha.15 keyframe-adjacent seeks versus alpha.14](assets/idr-boundary-alpha15.svg)

## Separate alpha.14 concurrent preview results

**1.37× the speed of optimized FFmpeg 9.1** for two concurrent 4K H.264 preview sessions with the same frame reuse (95% paired interval **1.23–1.45×**). Median time was **11.13 s vs 15.18 s**, with 49% less paired CPU time. Both clients share four logical CPUs. All output pixels and source timestamps matched, including a new real-video holdout.

![Matched alpha.14 concurrent preview speedup](assets/alpha14-session-vs-ffmpeg.svg)

[Linux alpha.14](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.14) · [Session quick start](SESSION-PREVIEW.md) · [Benchmark and raw data](BENCHMARK-SESSION-ALPHA14.md) · [한국어](README.ko.md)

One immutable, certified 4K CFR24 H.264 source per local session. The tool writes separate exact 1080p I420 previews and timestamp JSON. Linux x86-64 AVX2 only; these measurements don't describe general transcoding.

## Batch overlapping 4K preview requests

**1.63–1.78× the speed of optimized FFmpeg 9.1 for two overlapping 4K preview jobs.** Across separate London and Rhine Falls inputs, the paired 95% intervals were 1.52–1.73× and 1.69–1.89×. Alpha.13 publishes separate 1080p I420 output and PTS for each job. The FFmpeg baseline used the same deduplicated 12 times and generated the same two confirmed output sets. This is a scoped Linux x86-64 AVX2 preview tool, not a general-purpose transcoder.

![Paired speedups for alpha.13 batch previews](assets/alpha13-batch-vs-ffmpeg.svg)

[Linux alpha.13](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.13) · [Exact command, measurements and limits](BENCHMARK-BATCH-ALPHA13.md) · [한국어](README.ko.md)

**Ask your agent:** “Make two 1080p preview sets from the same 4K clip. Reuse overlapping timestamps and return both PTS manifests.”

```sh
printf 'first\t0/1,1/8,1/4\nsecond\t1/8,1/4,1/2\n' > requests.tsv
./bin/rvl-preview batch --input sample-left/clip.mp4 --manifest requests.tsv \
  --chroma left --output-dir batch-demo
```

The included sample returns `{"ok":true,"jobs":2,"unique_frames":4,"decode_route":"cfr24"}` and three exact frames per job. Ineligible input is rejected without running a standard fallback. Use `./bin/rvl-preview batch --help` for constraints.

## Separate alpha.12 single-preview results

**1.76–1.85× the speed of optimized FFmpeg 9.1 for selected 4K H.264 previews.** Alpha.12 reads a local MP4 and writes the same 1080p and 540p I420 frames and timestamps. On two 60-second NASA clips, each with 32 requests and four AMD EPYC 7763 logical CPUs, the median wall times were **9.36 vs 15.93 s** and **14.24 vs 24.50 s**. The speedup is the paired median, not the quotient of those separate medians.

![Two real 4K H.264 preview tests: Rattle 9.36 s vs FFmpeg 15.93 s on ISS, and 14.24 s vs 24.50 s on SDO. Paired 1.85× and 1.76×.](assets/cfr24-vs-ffmpeg.svg)

[Download alpha.12 for Linux x86-64 AVX2](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.12) · [Measure it yourself](BENCHMARK-POOL-ALPHA12.md) · [한국어](README.ko.md)

**Ask your agent:** “Extract four previews from this 4K clip, save both sizes, and verify the hashes.”

From the extracted alpha.12 archive:

```sh
./bin/rvl-preview --input sample/clip.mp4 --times 0/1,1/8,1/4,1/2 \
  --parallel 4 --decode-mode cfr24 --output-dir preview
(cd preview && sha256sum -c ../sample/expected.sha256)
```

The included sample returns `"decode_route":"cfr24"`. This mode is opt-in; other supported inputs use the standard decoder and report the actual route. Native Rattle O3 resizes the frames; pinned FFmpeg libraries demux and decode H.264. This is not a transcoder or a general FFmpeg replacement. Linux AVX2 only; macOS and Windows are not verified.

**Separate raw workflows.**

**4K raw I420 to 1080p and 540p in one read: 2.42–3.29× the speed of FFmpeg 9.1 on one logical CPU.**

**Raw I420 → NV12:** alpha.5 measured **3.42×** against FFmpeg 9.1 and **31.4×** against our first public release on the same NV12 input. [Separate NV12 study](BENCHMARK-RELEASE-NV12.md).

Rattle Video Lab is a set of Linux CLIs for preparing video frames. The raw
tools convert I420 to NV12, apply a luma lookup table, or resize packed 4K
I420 using native Rattle without launching FFmpeg. The separate sparse-preview
tool also reads supported H.264 MP4. The CLIs report frame counts and errors
as JSON for automation.

[Published Linux downloads](https://github.com/reikys/rattle-video-lab/releases) · [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

## Benchmarks

### alpha.12: 1080p only

On the same 60-second SDO footage, with 32 requested timestamps and **no 540p output**, alpha.12 measured **1.94×** against the conservative optimized FFmpeg 9.1 control (paired 95% interval 1.56–2.17×). Median elapsed time: 15.87 s vs 30.84 s on four logical CPUs; pixels and PTS matched exactly. [Single-output measurements and replay](BENCHMARK-POOL-ALPHA12-SINGLE1080.md).

![Exact 1080p-only comparison: Rattle 15.87 seconds versus optimized FFmpeg 30.84 seconds.](assets/alpha12-single1080.svg)

### alpha.11: 32 timestamps, dual output

[Read the 32-timestamp study and reproducible commands](BENCHMARK-POOL-ALPHA11.md). The independent seven-timestamp and [1080p-only](BENCHMARK-POOL-ALPHA10-SINGLE.md) results below use alpha.10 and are not pooled with this test.

### alpha.11: previewing a 60-second clip

On a distinct 60-second 4K CENTER clip, alpha.11 was **1.40×** against optimized FFmpeg 9.1 for 32 spread timestamps and **1.24×** for seven late timestamps against seek-enabled comparators. Both raw outputs and PTS matched exactly. [Longer-input benchmark and replay](BENCHMARK-POOL-ALPHA11-60S.md).

![Matched 60-second workflow: 32 spread timestamps 1.40×, seven late timestamps 1.24× against the conservative FFmpeg 9.1 controls.](assets/pool-alpha11-60s.svg)

### alpha.11: separate 32-timestamp CENTER run

**1.37× vs. optimized FFmpeg 9.1** in an independent CENTER run using NASA SDO observations, with exact 1080p and 540p outputs and PTS: **4.61 s vs. 6.24 s**. [Full results and replay](BENCHMARK-POOL-ALPHA11-CENTER.md).

![Alpha.11 CENTER 4.61 s vs optimized FFmpeg 9.1 6.24 s; paired 1.37×, 95% interval 1.27–1.48.](assets/pool-alpha11-center.svg)

### alpha.10: native parallel indexed previews

![Paired speed against tested parallel FFmpeg on four logical CPUs](assets/pool-alpha10-parallel.svg)

[Benchmark and exact reproduction](BENCHMARK-POOL-ALPHA10.md).

### alpha.9: 4K LEFT indexed H.264 previews

![Alpha.9 paired speed ratios against bounded parallel FFmpeg under the same four-CPU budget](assets/indexed-left-parallel-audit.svg)

[LEFT benchmark details and the separate parallel FFmpeg retest](BENCHMARK-INDEXED-LEFT.md). The chart shows the bounded parallel retest. These data are for the exact Linux package, not a standalone scaler or general H.264 conversion.

### alpha.7 benchmark: progressive CENTER indexed H.264 previews

![Paired performance of the packaged sparse-preview workflow and optimized FFmpeg](assets/indexed-sparse-preview.svg)

Read [the matched results and exact scope](BENCHMARK-SPARSE-PREVIEW.md). This
workflow uses bundled FFmpeg libraries for demux and decoding, and Rattle for
the two output scales. It is separate from the all-raw workflows below.

### New in alpha.6: 4K CENTER I420 to 1080p and 540p

![Measured alpha.6 vs FFmpeg 9.1 for two output resolutions with one and four logical CPUs](assets/raw-center-pyramid.svg)

Same raw input, byte-identical outputs: **2.42–3.29×** on one logical CPU
and **1.36–1.46×** with a four-logical-CPU budget, across two independent
fixtures. One 4-CPU p95 was higher despite an improved median. The
540p output uses two separately rounded 2×2 boxes, not a direct 4×4
average. [Methods, per-clip numbers and raw runs](BENCHMARK-RAW-PYRAMID.md).

### Earlier NV12 and LEFT tests

![Published alpha.5 vs FFmpeg 9.1 on raw NV12: 9.3 ms and 38.8 ms median wall time. The median of matched pairs was 3.42×, with a 95% interval of 2.36–6.21.](assets/ffmpeg-nv12-comparison.svg)

| Raw task | Earlier published alpha.5 vs FFmpeg 9.1 | Paired 95% interval |
|:--|--:|--:|
| 960×540 I420 → NV12, one logical CPU | **3.42×** | 2.36–6.21 |
| 4K LEFT I420 → 1080p I420, one logical CPU | **2.17×** | 1.62–2.69 |
| 4K LEFT I420 → 1080p I420, four-logical-CPU budget | **1.34×** | 1.10–1.57 |

The NV12 test processed the same 24 frames from input file to output close
in 12 matched blocks. Alpha.5's median was 9.3 ms against 38.8 ms for FFmpeg;
the speedup is the median of the paired ratios, not a division of those two
medians. The separate 4K LEFT tests used 24 matched pairs per CPU budget.
Every output matched the corresponding FFmpeg result byte for byte. No
claim here covers compressed decoding, encoding, or an entire FFmpeg pipeline.

[NV12 methods, raw runs and version history](BENCHMARK-RELEASE-NV12.md) · [4K LEFT methods and raw runs](BENCHMARK-RAW-LEFT.md)

## Quick start

From the unpacked alpha.6 Linux archive, keep the CLI and engine executables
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
./bin/rattle-pyramid --input sample/sample-4k-i420.yuv --output-dir pyramid --chroma-center --json
(cd pyramid && sha256sum -c ../sample/pyramid-expected.sha256)
./bin/rattle-video-lab --input sample/sample-left-4k.i420 --output left-output.i420 --width 3840 --height 2160 --box2-left --json
sha256sum -c sample/left-output.sha256
```

The NV12 and LUT commands report 3 frames; CENTER and fan-out report 2.
The LEFT sample reports 1 frame and `chroma_location: "left"`.
The standalone resize and fan-out half-size output match byte for byte. The checksums passed on the alpha.6 package. The Luma LUT changes only full-range luma code values; it is not
a color-managed transfer. Check the process exit code before trusting JSON.
If report delivery fails (exit 7), verify the destination before retrying.

**What it returns**

Observed JSON from the bundled gamma example. The elapsed time is from this
one sample run, not a benchmark.

```json
{"schema_version":1,"status":"ok","output":"gamma-output.nv12","frames":3,"elapsed_ms":3.166,"error":null}
```

![First frame from the verified bundled 8×4 synthetic sample: gray luma tiles before and after the gamma LUT. The highlighted code value changes from 53 to 73.](assets/gamma-sample.svg)

## Supported jobs

- **Raw I420 → NV12:** convert packed 8-bit planar input. An optional
  full-range luma LUT changes code values, not the color space.
- **4K I420 → 1080p I420:** choose `--box2-center` for CENTER or
  `--box2-left` for limited-range BT.709 LEFT input. Raw files carry no
  chroma metadata; the caller declares siting. See the [LEFT contract](BENCHMARK-RAW-LEFT.md)
  and [CENTER contract](BENCHMARK-RAW-CENTER.md).
- **One-read resolution pyramid:** produce 1080p and 540p CENTER I420 together with `rattle-pyramid`.
- **One-read fan-out:** produce full-size NV12 and half-size CENTER I420
  together with `rattle-fanout`.

## Raw-tool limits

Linux x86-64-v3 with AVX2, glibc 2.34 or later and a mounted `/proc`.
The published application is built with the official Rattle O3 toolchain
without application proof checking. It does not accept compressed media or
containers, process audio or timestamps, or ship native macOS/Windows
binaries. The separate [H.264 sparse-preview package](SPARSE-PREVIEW.md)
requires Linux AVX2 and glibc 2.35 or later. [Release notes](RELEASE-NOTES.md).






