# Rattle Video Lab

**Video processing for AI agents, built in Rattle.**

This alpha converts tightly packed 8-bit I420 frames to NV12 without changing
pixel values. Put it between an existing decoder and an NV12 consumer. The
frame conversion runs in Rattle; the launcher handles files and reports.
It does not run FFmpeg internally.

[Linux x86-64 release](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.1)
· [Quick start](#quick-start) · [Benchmarks](#benchmarks) · [한국어](README.ko.md)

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

The bundled example is a correctness check, not a speed comparison.
No measured end-to-end speed advantage is claimed for this release. Stage0
`--unproved` was used; this is neither an O3 build nor an assertion of formal
verification. Research preview for trusted samples, not production deployment.

The [byte-parity records](evidence/ffmpeg-byte-parity.jsonl) compare the Rattle
output to FFmpeg 9.1 at four frame sizes from 2×2 through 1920×1080. They
verify correctness, not speed. To repeat them, run
`python3 tools/check-ffmpeg-reference.py --ffmpeg /path/to/pinned-ffmpeg --require-version 9.1-74e4393595cf --native /path/to/rvl-native-core`.
FFmpeg is only needed for this independent comparison.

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
