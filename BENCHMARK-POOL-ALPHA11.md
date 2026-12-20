# 32-timestamp dual preview: alpha.11 vs FFmpeg 9.1

**1.33× against the fastest matched FFmpeg 9.1 route on this workload.**
The paired 95% bootstrap interval was **1.23–1.55×** across 12
balanced randomized blocks. Identical 1080p and 540p I420 bytes and exact
presentation timestamps (PTS) were required before a run could count.

![Paired benchmark: alpha.11 3.84 s versus optimized FFmpeg 9.1 5.12 s; 1.33×, 95% interval 1.23–1.55×.](assets/pool-alpha11-dense.svg)

The input is the opening 20 seconds of [NASA SVS’s ISS crew Earth observations,
April 2016](https://science.nasa.gov/svs/4k-video-from-the-iss-april-2016/),
including a short title and real orbital camera footage. The timed input was
normalized once to progressive 4K H.264 with 24 fps, 8-bit limited BT.709 and
LEFT chroma. No NASA media is bundled, and NASA does not endorse this project.
The requested times were `j × 3/5` s, `j=0…31`, and the first displayed frame
at or after each time was used.

| Method | Median wall (s) ↓ | p95 wall (s) ↓ | Frames/s ↑ | CPU time (s) ↓ | Max child RSS (MiB) ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rattle Video Lab alpha.11 | 3.84 | 4.55 | 8.34 | 13.56 | 107.1 |
| FFmpeg 9.1 streaming 4 decode / 2 scale | 5.12 | 7.04 | 6.25 | 15.35 | 200.1 |
| FFmpeg 9.1 grouped 4×1 | 5.79 | 7.20 | 5.53 | 16.06 | 120.8 |

All methods had the same four AMD EPYC 7763 logical CPUs, input, frame requests,
scale rule, output files, and durability checks. The FFmpeg revision was
`74e4393595cf2b5857f0da925c4e0dd74ea306e5`, with NASM/AVX2 and pthreads. Both streaming and
bounded grouped FFmpeg strategies were screened before the candidate was
timed; the two fastest eligible controls were then frozen and timed. The paired
statistic is the median of the per-block FFmpeg/Rattle ratios, which need not
equal the ratio of the two reported medians. CPU time and maximum single-child
RSS are separate; RSS is not total concurrent process memory. Package build
time was not measured for this comparison.

See [paired runs](evidence/alpha11-dense/paired-runs.csv), [machine-readable
metadata](evidence/alpha11-dense/evidence.json), and [reproduction notes](tools/sparse-preview/alpha11-dense/REPRODUCE.md).
All timed outputs were checked against a precomputed independent frame-selection oracle; the oracle did not supply their frame selections.
normalization and oracle generation were outside timing. The timed run includes
local file open, H.264 decode, resizing, writing both raw outputs and PTS,
and filesystem sync/publish. When configuration admission does not allow worker
reuse, supported files use the prior worker layout; no speed guarantee is
made for that path, arbitrary footage, full transcoding, encoding or audio.
Current executable support remains Linux x86-64 AVX2 only. The earlier
[seven-timestamp result](BENCHMARK-POOL-ALPHA10.md) is a separate alpha.10 study.
