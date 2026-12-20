# Rattle Video Lab

**Raw I420 → NV12 at 3.42× the speed of FFmpeg 9.1, with byte-identical output.**

**Release progress:** On that exact NV12 job, the current release ran at **31.4×** the speed of our first public release (295.8 ms → 9.3 ms median). [Version-by-version results](BENCHMARK-RELEASE-NV12.md).

Rattle Video Lab is a Linux CLI for preparing raw video frames. Use it to
convert planar I420 to NV12, apply a luma lookup table, or resize packed
4K I420 to 1080p. The operations run in native Rattle and do not launch
FFmpeg. The CLI reports frame counts and errors as JSON for automation.

[Download Linux alpha.5](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.5) · [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

## Benchmarks

![Published alpha.5 vs FFmpeg 9.1 on raw NV12: 9.3 ms and 38.8 ms median wall time. The median of matched pairs was 3.42×, with a 95% interval of 2.36–6.21.](assets/ffmpeg-nv12-comparison.svg)

| Raw task | Alpha.5 vs FFmpeg 9.1 | Paired 95% interval |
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

## Supported jobs

- **Raw I420 → NV12:** convert packed 8-bit planar input. An optional
  full-range luma LUT changes code values, not the color space.
- **4K I420 → 1080p I420:** choose `--box2-center` for CENTER or
  `--box2-left` for limited-range BT.709 LEFT input. Raw files carry no
  chroma metadata; the caller declares siting. See the [LEFT contract](BENCHMARK-RAW-LEFT.md)
  and [CENTER contract](BENCHMARK-RAW-CENTER.md).
- **One-read fan-out:** produce full-size NV12 and half-size CENTER I420
  together with `rattle-fanout`.

## Limits

Linux x86-64-v3 with AVX2, glibc 2.34 or later and a mounted `/proc`.
The published application is built with the official Rattle O3 toolchain
without application proof checking. It does not accept compressed media or
containers, process audio or timestamps, or ship native macOS/Windows
binaries. [Release notes](RELEASE-NOTES.md).
