# Rattle Video Lab

**Raw video processing for AI agents.** Convert packed 8-bit I420 to NV12,
apply an explicit full-range luma lookup table, resize packed 4K CENTER or explicitly declared LEFT I420
to 1080p, or produce full-resolution NV12 and half-size I420 in one read. The native Rattle engine
handles the frames; it does not call FFmpeg.

**Linux x86-64-v3 only (includes AVX2).** This is an official-toolchain O3
prerelease, built from the pinned upstream source without an application
proof. [Download Linux alpha.5](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.5) · [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

**New in alpha.5: raw 4K LEFT → 1080p I420 at 2.17× vs FFmpeg 9.1**
on one logical CPU, and **1.34×** with four logical CPUs available to each
tool. The packaged build matched every byte in 24 pairs at each CPU budget
on independent real footage. Compressed decode and encode are not included.

![Clean alpha.5 volume-matched raw LEFT package: 2.17x on one logical CPU and 1.34x with a four-CPU budget](assets/raw-left-packaged.svg)

[Clean-package replay, methods and earlier candidate ranges](BENCHMARK-RAW-LEFT.md#clean-alpha5-package-replay).

## Release speed: the same raw NV12 job

**Alpha.5 ran at 31.4× alpha.1's speed and 3.42× FFmpeg 9.1's speed** in a
same-input test: 24 raw 960×540 I420 frames converted to NV12, including
file I/O, on one logical Linux CPU. Output matched byte for byte.
The main jump was alpha.2 → alpha.3 (300.4 → 9.7 ms median) with the move
to native O3. Alpha.3 through alpha.5 all ran in roughly 9–10 ms;
those later releases add features rather than a demonstrated further gain
on the same NV12 job.

![Release comparison: alpha.1 295.8 ms, alpha.2 300.4 ms, alpha.3 9.7 ms, alpha.4 9.0 ms, alpha.5 9.3 ms, FFmpeg 9.1 38.8 ms; 12 blocks each](assets/release-nv12-comparison.svg)

[Raw measurements, methodology, and replay](BENCHMARK-RELEASE-NV12.md).
This is not a codec or 4K resize speed claim.

## Quick start

From the unpacked Linux candidate bundle, keep the CLI and engine executables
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
The standalone resize and fan-out half-size output match byte for byte. All four checksum lines returned `OK` in the staged
candidate. The Luma LUT changes only full-range luma code values; it is not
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

The standalone alpha.5 adds `--box2-left` for 3840×2160 tightly packed
8-bit I420 with limited-range BT.709 and LEFT chroma. It writes one 1920×1080
packed LEFT I420 file. This mode targets the exact pinned FFmpeg 9.1 x86
AVX2 SWS_AREA rounding for that profile. Headerless input carries no
chroma metadata: `--box2-left` is a caller declaration, not auto-detection
or a color-space conversion. The existing CENTER, NV12 and LUT modes are
separate.

```sh
./bin/rattle-video-lab --box2-left --width 3840 --height 2160 \
  --input 4k-left-bt709-limited.i420 --output 1080p-left.i420 --json
```

![Actual bundled sample U values, resized LEFT samples and exact difference against FFmpeg](assets/raw-left-exact-example.svg)

On the independent La Jolla Cove fixture, the candidate measured **2.91×**
(95% paired interval 2.40–3.44) under the one-logical-CPU budget and **1.56×**
(1.48–1.78) under four. This is candidate evidence, not a replay of a
published package. These are warm raw-file read-to-close benchmarks, not H.264, MP4,
encoder, NV12 or full-pipeline results. The one- and four-logical-CPU
budgets are separate. [Protocol, measured rows and fixture credit](BENCHMARK-RAW-LEFT.md)



**2.11× on real raw 4K→1080p footage vs pinned FFmpeg 9.1.**
The alpha.4 package matched all bytes in 24 pairs (95% interval 1.04–2.54)
on one logical AMD EPYC 7763 CPU. The earlier candidate measured 2.54× on
the same fixture, as shown below. No compressed decoding or encoding.

![Candidate study, raw 4K CENTER I420 to 1080p benchmark, independent footage 2.54×](assets/raw-center-box.svg)

![True Cloud timelapse input and Rattle output frames, magnified pixel crops and a zero-difference map versus FFmpeg](assets/center-scale-proof.jpg)

Frame excerpt: [Cloud timelapse](https://commons.wikimedia.org/wiki/File:Cloud_timelapse.webm)
by John Fowler (away), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
The display shows normalized CENTER source and actual resized output with crops.


### Resize packed 4K CENTER I420 to 1080p

On the independent *Cloud timelapse* fixture, the Linux v0.1.0-alpha.4
candidate wrote the same 1080p I420 bytes as pinned FFmpeg 9.1 with a paired
median speed ratio of **2.54× (95% interval 2.26–2.69)**. This is the
**raw 4K→1080p CENTER resize** only: read packed 8-bit I420, apply a 2×2 box
filter, and close one packed I420 output. It does not measure or support
H.264 decoding in this mode, and is separate from the NV12 and gamma tests.

```sh
./bin/rattle-video-lab --box2-center --width 3840 --height 2160 \
  --input input-3840x2160-center.i420 --output output-1920x1080-center.i420 --json
```

Use a new output filename. Supply already CENTER-sited, tightly packed raw
I420; the flag selects the fixed-size raw mode and does not check or convert
chroma siting. The candidate was built with the official Rattle toolchain at
O3, without application proof. [Benchmark protocol, data and credits](BENCHMARK-RAW-CENTER.md)


**Measured task:** numeric luma gamma 0.8 plus I420→NV12 layout conversion,
from warm packed raw-file read through output close on cloud disk. Each
comparison processed 120 frames; the output matched the independently
computed reference byte for byte. Both routes used the same single logical
CPU. This is not a gain for plain NV12 interleave, 4K fan-out, compressed
decode, encoding, or a complete video pipeline.

| Source fixture | Dimensions | Selected FFmpeg 9.1 wall median / p95 | Rattle O3 wall median / p95 | Paired median ratio (95% interval) |
|:--|:--|--:|--:|--:|
| Sintel trailer | 854×480 | 125.8 / 322.2 ms | 54.5 / 75.6 ms | **2.28×** (2.09–2.65) |
| MDN Flower | 960×540 | 149.3 / 214.0 ms | 76.3 / 125.5 ms | **2.10×** (1.73–2.22) |

FFmpeg is pinned to `74e4393595cf2b5857f0da925c4e0dd74ea306e5`. A separate
pilot chose the faster of two equivalent routes for each fixture: `-pix_fmt
nv12` for Sintel, and an explicit `format=nv12` filter for Flower. Reported
ratios are medians of 24 interleaved **paired** time ratios, not quotients of
the separate medians. Intervals use 20,000 paired bootstrap resamples. Input
preparation and post-run output hashing are outside the timer.

**Audit the result:** [Sintel summary](evidence/sintel/summary.json) and
[raw runs](evidence/sintel/runs.csv) · [Flower summary](evidence/flower/summary.json)
and [raw runs](evidence/flower/runs.csv). Recompute the medians, p95, byte-hash
checks and bootstrap intervals from the recorded rows:

```sh
python3 tools/render-raw-gamma.py
```

The candidate was built using the official from-source Rattle bootstrap at
`3237c1496bb7566637d2bacf51c67d8c984d4e56`, optimized O3, **unproved app**.
The bundle records compiler and source digests in `BUILD-PROVENANCE.txt`.
[Benchmark protocol, fixture hashes, and fresh measurement commands](BENCHMARKS.md#measure-again-on-linux)

![Raw luma gamma plus NV12, official-toolchain O3 candidate: Sintel 2.28× (paired 95% bootstrap interval 2.09–2.65); Flower 2.10× (1.73–2.22). 24 pairs per clip, one CPU, byte-identical outputs, no codec.](assets/raw-gamma-nv12.svg)

### Plain I420 → NV12, without a lookup table

![Published Linux alpha.3, plain I420 to NV12: MDN Flower 2.49× (paired 95% bootstrap interval 2.24–2.76); Sintel 2.34× (2.15–2.48). Each used 24 pairs on one CPU and produced byte-identical outputs.](assets/plain-i420-nv12.svg)

The **published v0.1.0-alpha.3** Linux binary converted 120 packed I420
frames to a byte-identical NV12 file **2.49× as fast on MDN Flower** and
**2.34× on the Sintel trailer** as the tested optimized FFmpeg 9.1 route.
Each figure is the median of 24 paired file-to-file wall-time ratios on
the same one logical CPU. There was no luma LUT, range conversion, resize,
decoding, or encoding in the timed work. This is a separate audit of the
existing release, not a new build or the gamma 0.8 benchmark above.

| Fixture | FFmpeg wall median / p95 | Rattle wall median / p95 | Paired median (95% interval) |
|:--|--:|--:|--:|
| MDN Flower, 960×540 | 79.4 / 166.5 ms | 32.3 / 72.4 ms | **2.49×** (2.24–2.76) |
| Sintel trailer, 854×480 | 68.4 / 105.4 ms | 29.8 / 68.8 ms | **2.34×** (2.15–2.48) |

[Raw runs](evidence/plain-nv12-runs.csv) · [Summary](evidence/plain-nv12-summary.json)
· [Reproduction protocol](BENCHMARK-PLAIN-NV12.md)

## Limits

This bundle does not accept compressed media or containers and does not
process audio or timestamps. There is no native macOS or Windows build.
The separate H.264 full-pipeline performance target remains unmet. Do not
read the raw timings as an H.264 or general FFmpeg replacement claim.
