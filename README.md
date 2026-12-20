# Rattle Video Lab

**Raw video processing for AI agents.** Convert packed 8-bit I420 to NV12,
apply an explicit full-range luma lookup table, or read one 4K stream and
write full-size NV12 and half-size CENTER I420. The native Rattle engine
handles the frames; it does not call FFmpeg.

**Linux x86-64-v3 only (includes AVX2).** This is an official-toolchain O3
prerelease, built from the pinned upstream source without an application
proof. [Download Linux alpha.3](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.3) · [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

![Raw luma gamma plus NV12, official-toolchain O3 candidate: Sintel 2.28× (paired 95% bootstrap interval 2.09–2.65); Flower 2.10× (1.73–2.22). 24 pairs per clip, one CPU, byte-identical outputs, no codec.](assets/raw-gamma-nv12.svg)

## Quick start

From the unpacked Linux candidate bundle, keep the CLI and engine executables
together in `bin/`. The samples run without Git, a Rattle compiler, or FFmpeg
installed. Use a trusted writable working directory, glibc 2.34 or later (tested on
2.41), and a mounted `/proc`. Use new output paths. Atomic file output
requires a writable filesystem supporting `O_TMPFILE` and `linkat`; fan-out
requires `renameat2(RENAME_NOREPLACE)`. Raw stdout is streaming and not
atomic: discard streamed bytes if the command fails.

**Ask your agent:** “Run the three raw-video examples, check exit status and
frame counts, then verify all four output checksums.”

```sh
./bin/rattle-video-lab --input sample/sample-i420.yuv --output sample-output.nv12 --width 8 --height 4 --json
./bin/rattle-video-lab --input sample/sample-i420.yuv --output gamma-output.nv12 --width 8 --height 4 --luma-lut sample/gamma08.lut --range-full --json
./bin/rattle-fanout --input sample/sample-4k-i420.yuv --output-dir fanout --chroma-center --json
sha256sum -c sample/expected-output.sha256
```

The first two commands return `status: "ok"` and `frames: 3`. The fan-out
command returns `status: "ok"` and `frames: 2`, with full-resolution NV12
and 1920×1080 I420. All four checksum lines returned `OK` in the staged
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
