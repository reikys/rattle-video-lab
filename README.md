# Rattle Video Lab

**Video processing for AI agents, built in Rattle.**

This alpha converts tightly packed 8-bit I420 frames to NV12 without changing
pixel values. Put it between an existing decoder and an NV12 consumer. The
frame conversion runs in Rattle; the launcher handles files and reports.
It does not run FFmpeg internally.

[Linux x86-64 release](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.2)
· [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

![Performance highlights: Mac optimized C resize kernel 8.15×, real FFmpeg H.264 decoder tuning 1.88×, and exact Rattle output through 1080p](assets/performance-highlights.svg)

- **8.15×** · Reported Mac C resize-kernel acceleration.
- **1.88×** · Independently measured FFmpeg H.264 decoder-thread speedup on one real clip.
- **4/4** · Tested sizes where the Linux Rattle alpha matched FFmpeg output byte for byte.

**[Download the Linux alpha](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.2)** · **[Watch the actual output](assets/alpha-real-output.gif)** · **[Benchmarks](#benchmarks)** · **[한국어](README.ko.md)**

## Why Rattle?

Rattle Video Lab moves custom frame operations into a standalone Rattle engine,
rather than wrapping another FFmpeg command. That lets us test pixel parity at
the boundary between decoding and encoding and work on the frame-processing
hot path without changing codecs or output quality. The published alpha is the
executable correctness baseline; optimized Rattle performance is the next
separate measurement, not a claim borrowed from C or FFmpeg.

![Actual I420 input, Rattle NV12 output, and a zero difference map against FFmpeg 9.1](assets/alpha-sample-diff.png)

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

Actual report from the baseline packaged sample workflow. Runtime varies by machine;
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
- Named output requires a writable filesystem supporting Linux anonymous files
  (`O_TMPFILE`) and linking them to the final directory. Use a trusted working
  directory and a verified installation.
- Alpha.2 publishes file output only after a successful conversion and length
  check, without replacing an existing path. Only one concurrent writer can
  claim a new destination. The filesystem commit is atomic, not an fsync
  crash-durability guarantee. With `--output - --json`, only video bytes
  go to stdout; the structured report goes to stderr. Streams are not atomic.
  Exit 4 means the path exists. An exit 7 means the report could not be
  delivered; check the output before you retry. Get exact options with
  `./bin/rattle-video-lab --help`.

![Actual CLI quick start: 3 frames, verified 144-byte result, exit 4 on a destination collision, and the original output preserved](assets/agent-quickstart-proof.svg)

[Exact quick-start verification data](evidence/agent-quickstart-verification.json)

## Benchmarks

### Mac resize kernel: 8.15× in the reported kernel test

The optimized **C** 2:1 resize kernel on an Apple M4 Max was reported at
- **8.15×** versus FFmpeg in the kernel-only test. This is not a Rattle result,
a full-video speedup, or a macOS Rattle release. Raw Mac timing data is not included.

### Rattle correctness: exact output through 1080p

The published Linux Rattle alpha matched pinned FFmpeg 9.1 byte for byte on
4 input sizes (2×2, 8×4, 66×34 and 1920×1080), three frames each. The
[raw parity records](evidence/ffmpeg-byte-parity.jsonl) are reproducible:

```sh
python3 tools/check-ffmpeg-reference.py --ffmpeg /path/to/pinned-ffmpeg --require-version 9.1-74e4393595cf --native /path/to/rvl-native-core
```

These tests establish output correctness, not a verified Rattle speedup.

### Real H.264 decoder diagnostic

![Median FFmpeg H.264 decode time at four thread settings](assets/h264-ffmpeg-decoder.svg)

Pinned FFmpeg 9.1 decoded the [MDN Flower sample](https://github.com/mdn/shared-assets/blob/main/videos/flower.mp4)
(H.264, 960×540, 150 frames) to a null sink in 12 interleaved rounds on the same four
logical CPUs. All modes produced identical pixels, frame order, and PTS.
Frame+slice (four threads) vs one frame thread had a paired median speed ratio
of **1.88×** (95% bootstrap interval **1.72–2.20×**).
This is an **FFmpeg decoder tuning control**, not a Rattle or end-to-end gain.

| FFmpeg thread mode | Median wall | Wall p95 | Median CPU |
|:--|--:|--:|--:|
| frame 1 | 468.6 ms | 560.5 ms | 495.2 ms |
| frame 4 | 244.6 ms | 333.8 ms | 560.8 ms |
| slice 4 | 419.7 ms | 487.9 ms | 446.0 ms |
| frame+slice 4 | 227.9 ms | 582.4 ms | 529.1 ms |

[Decoder data](evidence/h264-decode-flower-runs.csv) · [Summary](evidence/h264-decode-flower.json) ·
[Reproduction script](tools/bench-real-h264-decode.py)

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
