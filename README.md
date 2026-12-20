# Rattle Video Lab

**Video processing for AI agents, built in Rattle.**

This alpha converts tightly packed 8-bit I420 frames to NV12 without changing
pixel values. Put it between an existing decoder and an NV12 consumer. The
frame conversion runs in Rattle; the launcher handles files and reports.
It does not run FFmpeg internally.

[Linux x86-64 release](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.1)
· [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

![Actual I420 input, Rattle NV12 output, and a zero difference map against FFmpeg 9.1](assets/alpha-sample-diff.png)

**[Download the Linux alpha](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.1)** · **[Watch the actual output](assets/alpha-real-output.gif)** · **[Benchmarks](#benchmarks)** · **[한국어](README.ko.md)**

## Quick start

Unpack the Linux archive and enter its directory. No Git checkout, Rattle
compiler, or FFmpeg installation is needed for the bundled example.

**Ask your agent:** “Convert the bundled I420 sample to NV12, then verify that
the output hash matches the reference.”

**What it runs**

```sh
./bin/rattle-video-lab --input sample/fixture-i420.yuv --output sample/result-nv12.yuv --width 8 --height 4 --json
sha256sum -c expected-output.sha256
```

**What it returns**

Actual report from the packaged sample workflow. Runtime varies by machine;
this number is not a benchmark.

```json
{
  "schema_version": 1,
  "status": "ok",
  "output": "sample/result-nv12.yuv",
  "frames": 3,
  "elapsed_ms": 0.605,
  "error": null
}
```

The verified output is 144 bytes. SHA-256:

```text
2211d4036dea87350dd893c56ce5d2ca92de009f35e06ba12a9071240c4578c0
```

## Supported inputs

- Linux x86-64 with glibc 2.34 or later and `/proc` mounted.
  Tested on an AVX2-capable cloud host; musl/Alpine, Mac and Windows are not tested.
- Headerless, tightly packed I420; even width and height, at most 1920×1080.
- No container decoding, codec encoding, timing metadata, or stride padding.
- Use a trusted private working directory and a verified installation.
- Existing files are never overwritten. With `--output - --json`, only video bytes
  go to stdout; the structured report goes to stderr. Get exact options with
  `./bin/rattle-video-lab --help`.

## Benchmarks

**Alpha bottleneck:** this Stage0 build is slower in the measured raw conversion.
The earlier **8.15×** result was a separate, user-reported optimized C kernel
on an Apple M4 Max, not Rattle and not a whole-video result.

![Measured median file-to-file time: FFmpeg 0.338 s and Rattle Stage0 alpha 3.225 s](assets/alpha-nv12-wall-time.svg)

### Same task, same Linux CPU

48 tightly packed 1920×1080 I420 frames → NV12, one logical AMD EPYC 7763 CPU,
warm file read through output close, 12 interleaved pairs. Every output matched
the independent NV12 byte oracle. The timer excludes hashing and fsync.

| Implementation | Wall median | Wall p95 | CPU median | FPS median | Output MB/s | Peak RSS¹ |
|:--|--:|--:|--:|--:|--:|--:|
| Pinned FFmpeg 9.1 | 0.338 s | 0.820 s | 0.334 s | 142.7 | 443.9 | 66.1 MiB |
| Rattle v0.1.0-alpha.1, Stage0 | 3.225 s | 3.665 s | 3.130 s | 14.9 | 46.3 | 27.1 MiB |

The paired median Rattle speed relative to FFmpeg was **0.100×**
(95% bootstrap interval **0.091–0.140×**). ¹Peak RSS is Linux wait4
accounting, not simultaneous total process-group memory.
This is a synthetic, warm-cache conversion test, not an H.264 pipeline,
an O3 result, or a separate real-video holdout.

### Earlier Mac experiments (reported, not reproduced here)

| Scope | Implementation and comparison | Reported result |
|:--|:--|--:|
| 2:1 resize kernel only | Optimized C vs FFmpeg, Apple M4 Max | 8.15× speedup |
| H.264, file-to-file (earlier run) | C acceleration in the full pipeline | about 1.05× |
| H.264 noise input, tuned four-filter-thread FFmpeg baseline (separate run) | C acceleration, paired 95% interval 0.987–1.029 | 1.007× |

The Mac reports do not establish a Rattle speedup or macOS runtime support.
No raw Mac timing files are included here; they are not mixed with the Linux chart.

[Raw paired runs](evidence/alpha-nv12-runs.csv) ·
[Summary and run limits](evidence/alpha-nv12-benchmark.json) ·
[Four-size byte parity](evidence/ffmpeg-byte-parity.jsonl) ·
[Visual verification hashes](assets/alpha-visual-evidence.json)

To reproduce the speed baseline with the same pinned FFmpeg build and verified alpha binary:

```sh
python3 tools/bench-alpha-nv12.py ./new-benchmark /path/to/pinned-ffmpeg /path/to/rattle-video-lab
```

The comparison image and GIF are generated from actual converted video bytes.
To regenerate with Pillow and the same executables:

```sh
python3 tools/render-benchmark-visuals.py ./new-visuals ./new-visual-work   /path/to/pinned-ffmpeg /path/to/rattle-video-lab evidence/alpha-nv12-benchmark.json
```

The alpha uses official Stage0 with `--unproved`, not O3 or formal verification.

## Build from source

Use Linux x86-64, Bash, GNU utilities, a C compiler and Python 3. Build AnTT
from the pinned [Rattle source tree](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
following that tree's instructions. The initial Stage0 run is memory- and
time-intensive. The build uses a writable private AnTT cache.

```sh
bash tools/build-linux.sh /path/to/pinned-rattle /path/to/antt ./new-build
```

The bundled binary does not require these build tools. The release includes
upstream license notices and a build-provenance file.
