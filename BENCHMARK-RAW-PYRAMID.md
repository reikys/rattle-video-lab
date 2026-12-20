# Two raw output sizes, one read

The published Linux alpha.6 binary reads tightly packed 3840×2160 8-bit
CENTER I420 and writes both 1920×1080 and 960×540 CENTER I420 in one pass.
The 540p output is a cascade: it averages the already rounded 1080p
samples in a second 2×2 box step. A direct 4×4 average is a different
operation. The caller declares CENTER; raw files contain no siting
metadata. This does not decode, encode, or process containers.

![Raw cascade with alpha.6 compared to FFmpeg 9.1: Big Buck Bunny 3.29× and 1.46×, Rheinfall 2.42× and 1.36×, for one and four logical CPU budgets](assets/raw-center-pyramid.svg)

| Independent clip | Logical CPU budget | Paired speedup (95% interval) | Rattle median / p95 | FFmpeg median / p95 |
|:--|--:|--:|--:|--:|
| Big Buck Bunny | 1 | **3.29× (2.12–4.79)** | 157.8 / 202.1 ms | 415.4 / 1074.2 ms |
| Rheinfall | 1 | **2.42× (2.14–3.40)** | 132.3 / 199.9 ms | 340.4 / 598.6 ms |
| Big Buck Bunny | 4 | **1.46× (1.10–2.05)** | 184.7 / 474.3 ms | 260.6 / 459.0 ms |
| Rheinfall | 4 | **1.36× (1.05–1.76)** | 154.8 / 289.6 ms | 206.7 / 465.1 ms |

For Big Buck Bunny at four CPUs, the package had a higher p95 despite the
better paired median. Reported speedups are the medians of within-block
ratios, not ratios of the standalone medians. The intervals use a paired
bootstrap. These are scope-specific file-to-file timings, not FFmpeg-wide
or compressed video performance.

## What was measured

- Exact release-shaped Linux alpha.6 binary after extraction, with official
  Rattle O3 and application proof checking disabled. The native core SHA-256
  was `ebf3382f2ce1ec9dbe7a8e77d81268cdb3941da8757976150779a5c1f420f411`.
  The launcher SHA-256 was
  `f1209d85a08183610e3da98efa352f03f66c29c137d82403aad628669c1a6632`.
- A single pinned FFmpeg 9.1 AVX2 graph at revision
  `74e4393595cf2b5857f0da925c4e0dd74ea306e5`, scaling to 1080p and splitting
  that branch to produce 540p. The scale and graph worker settings were
  chosen on a third development clip: one thread for the one-logical-CPU
  case, four for the four-logical-CPU case. Neither holdout was used to tune
  the engine, the reference graph, or the CPU setting.
- Each clip contributed 24 raw 4K frames. Ten alternating pairs per
  combination after warmup; same Linux host, CPU affinity, input and
  output bytes. Timed process start, file I/O, output close and
  publication of the two-file result. No read-ahead preprocessing,
  decoding, encoding, physical disk synchronization, or post-run hashing
  inside the timer. All outputs matched the independent two-pass
  rounding oracle. Byte counts, timings, p95, CPU time, and RSS are in
  the per-clip data.
- [Big Buck Bunny runs](evidence/raw-pyramid/bbb-runs.jsonl) ·
  [summary](evidence/raw-pyramid/bbb-summary.json) ·
  [Rheinfall runs](evidence/raw-pyramid/rheinfall-runs.jsonl) ·
  [summary](evidence/raw-pyramid/rheinfall-summary.json)

## Reproduce

Use a Linux x86-64-v3 host with four allowed logical CPUs, a prepared
24-frame raw CENTER I420 file at 3840×2160, a pinned FFmpeg binary, and
the verified package. The preparation and checksums are outside timing.
A new machine or input may yield different results.

```sh
cc -std=c11 -O2 tools/oracle-pyramid.c -o pyramid-oracle
./pyramid-oracle sample-24frames-4k-center.i420 ref1080.i420 ref540.i420
sha256sum ref1080.i420 ref540.i420 > expected-sha256.txt
python3 tools/bench-raw-pyramid.py \
  --ffmpeg /absolute/path/to/ffmpeg-9.1 \
  --pyramid /absolute/path/to/bin/rattle-pyramid \
  --input sample-24frames-4k-center.i420 --oracle-hashes expected-sha256.txt \
  --cpus 2,3,4,5 --new-output-dir fresh-pyramid-results
python3 tools/summarize-raw-pyramid.py fresh-pyramid-results
```

The output is a new directory containing both packed I420 files.
Do not interpret the result as a single-pass 4×4 resize or a codec benchmark.

### Footage credits

The raw inputs were derived from [Big Buck Bunny 4K](https://commons.wikimedia.org/wiki/File:Big_Buck_Bunny_4K.webm)
© Blender Foundation, and [Rheinfall (Rhine Falls)](https://commons.wikimedia.org/wiki/File:Rheinfall_(Rhine_Falls).webm)
by Harry TheSea, both [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
Wikimedia sources were previously clipped, normalized to CENTER and encoded
for private fixtures. This study takes the first 24 decoded frames of each of
those prepared clips. [Big Buck Bunny hashes](evidence/raw-pyramid/bbb-fixture.SHA256) ·
[Rheinfall hashes](evidence/raw-pyramid/rheinfall-fixture.SHA256).
No source footage is bundled.
